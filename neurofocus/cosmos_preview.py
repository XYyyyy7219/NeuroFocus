"""Opt-in OpenGL technical preview. Archive data and the gate A synthetic benchmark share a viewport."""
from math import radians, tan
from time import perf_counter

from PySide6.QtCore import Qt, Signal, QTimer, QVariantAnimation, QEasingCurve, QSize
from PySide6.QtGui import QSurfaceFormat, QVector3D
from PySide6.QtOpenGL import QOpenGLFramebufferObject, QOpenGLBuffer, QOpenGLShader, QOpenGLShaderProgram, QOpenGLVertexArrayObject
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from shiboken6 import delete

from .cosmos_scene import DUST_COUNTS, ENV_COUNTS, FOV, Orbit, SAMPLE_COUNT, STRIDE, sample_volume
from .cosmos_selection import StarPicker
from . import cosmos_shaders as shaders
from . import cosmos_stellar_gl as stellar

GL_POINTS, GL_TRIANGLES, GL_FLOAT = 0, 4, 0x1406
GL_BLEND, GL_PROGRAM_POINT_SIZE = 0x0BE2, 0x8642
GL_ONE, GL_ONE_MINUS_SRC_COLOR, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA = 1, 0x0301, 0x0302, 0x0303


class CosmosView(QOpenGLWidget):
    failed = Signal(str)
    camera_changed = Signal()
    panorama_requested = Signal()
    hovered = Signal(object)
    picked = Signal(object)
    activated = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        fmt = QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(QSurfaceFormat.CoreProfile)
        fmt.setSamples(0)
        fmt.setDepthBufferSize(24)
        self.setFormat(fmt)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName("三维实验视口")
        self.orbit = Orbit()
        self.flight = QVariantAnimation(self)
        self.flight.setStartValue(0.)
        self.flight.setEndValue(1.)
        self.flight.setDuration(300)
        self.flight.setEasingCurve(QEasingCurve.InOutCubic)
        self.flight.valueChanged.connect(self.advance_flight)
        self.flight.finished.connect(self.finish_flight)
        self.flight_from = self.flight_to = None
        self.allow_flight = True
        self.quality = 1
        self.map_mode = False
        self.close_up = False
        self.volume = None
        self.pending_upload = False
        self.frames = 0
        self.backend = ""
        self.failure = ""
        self.programs = {}
        self.buffer = self.vao = self.scaled_buffer = None
        self.render_size = (0,0)
        self.last_pointer = None
        self.pressed_at = None
        self.dragged = False
        self.picker_state = None
        self.picker = None
        self.setMouseTracking(True)
        self.init_ms = 0.
        self.anchor = None
        self.anchor_index = -1
        self.animation = QTimer(self)
        self.animation.setInterval(41)
        self.animation.timeout.connect(self.update)
        self.moving_surface = False
        self.moving_clouds = False
        self.cloud_time = 0.
        self.cloud_since = None
        self.animation_time = 0.
        self.running_since = None

    def initializeGL(self):
        began = perf_counter()
        ctx = self.context()
        self.gl = ctx.functions()
        self.backend = self.gl.glGetString(0x1F01) + " / " + self.gl.glGetString(0x1F02)
        self.failure = ""
        ctx.aboutToBeDestroyed.connect(self.release_resources, Qt.DirectConnection)
        try:
            if ctx.format().version() < (3, 3):
                raise RuntimeError("需要桌面 OpenGL 3.3")
            programs = [
                ("points", shaders.POINT_VERTEX, shaders.POINT_FRAGMENT),
                ("sky", shaders.SCREEN_VERTEX, shaders.ARCHIVE_SKY if self.volume is not None else shaders.SKY_FRAGMENT),
                ("surface", shaders.SCREEN_VERTEX, shaders.SURFACE_FRAGMENT),
            ]
            if self.volume is not None:
                programs.append(("stellar",stellar.VERTEX,stellar.FRAGMENT))
            for name, vertex, fragment in programs:
                program = QOpenGLShaderProgram(self)
                self.programs[name] = program
                if name=="stellar" and not program.addShaderFromSourceCode(QOpenGLShader.Geometry,stellar.GEOMETRY):
                    raise RuntimeError(program.log())
                if not (program.addShaderFromSourceCode(QOpenGLShader.Vertex, vertex)
                        and program.addShaderFromSourceCode(QOpenGLShader.Fragment, fragment)
                        and program.link()):
                    raise RuntimeError(program.log())
            self.vao = QOpenGLVertexArrayObject()
            if not self.vao.create():
                raise RuntimeError("顶点数组创建失败")
            self.vao.bind()
            self.buffer = QOpenGLBuffer(QOpenGLBuffer.VertexBuffer)
            if not self.buffer.create() or not self.buffer.bind():
                raise RuntimeError("顶点缓冲创建失败")
            payload = self.volume.payload if self.volume is not None else sample_volume()
            self.buffer.allocate(payload, len(payload))
            if self.buffer.size() != len(payload):
                raise RuntimeError("星点数据上传不完整")
            self.pending_upload = False
            points = self.programs["points"]
            points.bind()
            fields = [(0,0,3),(1,3,3),(2,6,1)]
            if self.volume is not None:
                fields.append((3,7,1))
            stride = (8 if self.volume is not None else STRIDE)*4
            for index, offset, size in fields:
                points.enableAttributeArray(index)
                points.setAttributeBuffer(index, GL_FLOAT, offset*4, size, stride)
            points.release()
            self.vao.release()
            self.buffer.release()
            self.gl.glEnable(GL_PROGRAM_POINT_SIZE)
            self.init_ms = (perf_counter()-began)*1000
        except (RuntimeError, ValueError) as exc:
            self.failure = str(exc)
            self.failed.emit(self.failure)

    def release_resources(self):
        self.makeCurrent()
        self.release_scaled_buffer()
        if self.buffer:
            self.buffer.destroy()
        if self.vao:
            self.vao.destroy()
        for program in self.programs.values():
            delete(program)
        self.programs.clear()
        self.buffer = self.vao = None
        self.doneCurrent()

    def camera(self):
        """Use a narrow field from overhead while preserving the orbit target and scale."""
        if self.map_mode and self.anchor is None:
            distance = self.orbit.distance*tan(radians(FOV/2))/tan(radians(3.5))
            return Orbit(0.,1.57079,distance,self.orbit.target),7.
        return self.orbit,FOV

    def projection(self):
        camera,fov = self.camera()
        return camera.matrix(self.width(),self.height(),fov)

    def screen_pass(self, name, aspect):
        program = self.programs[name]
        program.bind()
        camera,fov = self.camera()
        radial,right,up = camera.basis()
        self.gl.glUniform1f(program.uniformLocation("slope"),tan(radians(fov/2)))
        for key, value in (("radial",radial),("rightAxis",right),("upAxis",up)):
            program.setUniformValue(program.uniformLocation(key), value)
        self.gl.glUniform1f(program.uniformLocation("aspect"), aspect)
        if name == "sky" and self.volume is not None:
            elapsed = perf_counter()-self.cloud_since if self.cloud_since is not None else 0.
            self.gl.glUniform1f(program.uniformLocation("cloudSeconds"), self.cloud_time+elapsed)
        if name == "surface":
            program.setUniformValue(program.uniformLocation("eye"), self.orbit.target+radial*self.orbit.distance)
            self.gl.glUniform1i(program.uniformLocation("detail"), self.quality)
        self.gl.glDrawArrays(GL_TRIANGLES,0,3)
        program.release()

    def release_scaled_buffer(self):
        if self.scaled_buffer is not None:
            delete(self.scaled_buffer)
            self.scaled_buffer = None

    def paintGL(self):
        if self.failure or not self.vao or self.window().isMinimized():
            return
        dpr = self.devicePixelRatioF()
        width, height = max(1,round(self.width()*dpr)), max(1,round(self.height()*dpr))
        output_width,output_height = width,height
        scale = (.66,.85,1.)[self.quality] if self.volume is not None else 1.
        if scale<1.:
            size = QSize(max(1,round(width*scale)),max(1,round(height*scale)))
            if self.scaled_buffer is None or self.scaled_buffer.size()!=size:
                self.release_scaled_buffer()
                self.scaled_buffer = QOpenGLFramebufferObject(size,QOpenGLFramebufferObject.Depth)
            if self.scaled_buffer.isValid() and self.scaled_buffer.bind():
                width,height = size.width(),size.height()
            else:
                self.release_scaled_buffer()
                self.gl.glBindFramebuffer(0x8D40,self.defaultFramebufferObject())
        else:
            self.release_scaled_buffer()
        self.render_size = (width,height)
        self.gl.glViewport(0,0,width,height)
        self.vao.bind()
        if self.pending_upload:
            self.buffer.bind()
            self.buffer.allocate(self.volume.payload,len(self.volume.payload))
            self.buffer.release()
            self.pending_upload = False
        self.gl.glDisable(GL_BLEND)
        self.gl.glDisable(0x0B71)  # GL_DEPTH_TEST
        self.screen_pass("sky",width/height)
        self.gl.glEnable(GL_BLEND)
        # Bounded accumulation protects the dense edge-on nucleus on an 8-bit target.
        self.gl.glBlendFunc(GL_ONE,GL_ONE_MINUS_SRC_COLOR)
        points = self.programs["points"]
        points.bind()
        camera,fov = self.camera()
        points.setUniformValue(points.uniformLocation("viewProjection"),camera.matrix(width,height,fov))
        self.gl.glUniform1f(points.uniformLocation("focalPixels"), height/(2*tan(radians(fov/2))))
        dust = points.uniformLocation("dust")
        self.gl.glUniform1i(dust, 0)
        self.gl.glDrawArrays(GL_POINTS, 0, ENV_COUNTS[self.quality])
        if not self.close_up:
            count = len(self.volume.stars) if self.volume is not None else SAMPLE_COUNT
            grains = (self.volume.dust_count*(self.quality+1)//3 if self.volume is not None
                      else DUST_COUNTS[self.quality])
            if self.volume is None:
                self.gl.glDrawArrays(GL_POINTS, ENV_COUNTS[-1], count)
            self.gl.glUniform1i(dust, 1)
            self.gl.glDrawArrays(GL_POINTS, ENV_COUNTS[-1]+count, grains)
        points.release()
        if self.volume is not None:
            self.draw_archive_stars(width,height)
        if self.close_up:
            self.gl.glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
            self.screen_pass("surface",width/height)
        self.gl.glDisable(GL_BLEND)
        self.vao.release()
        if self.scaled_buffer is not None:
            extra = self.context().extraFunctions()
            dest = self.defaultFramebufferObject()
            extra.glBindFramebuffer(0x8CA8,self.scaled_buffer.handle())  # GL_READ_FRAMEBUFFER
            extra.glBindFramebuffer(0x8CA9,dest)  # GL_DRAW_FRAMEBUFFER
            extra.glBlitFramebuffer(0,0,width,height,0,0,output_width,output_height,0x4000,0x2601)
            extra.glBindFramebuffer(0x8D40,dest)
            self.gl.glViewport(0,0,output_width,output_height)
        self.frames += 1

    def draw_archive_stars(self,width,height):
        p = self.programs["stellar"]
        p.bind()
        camera,fov = self.camera()
        radial,right,up = camera.basis()
        eye = camera.target+radial*camera.distance
        for key,value in (("viewProjection",camera.matrix(width,height,fov)),("eye",eye),
                          ("radial",radial),("rightAxis",right),("upAxis",up)):
            p.setUniformValue(p.uniformLocation(key),value)
        gl = self.gl
        gl.glUniform2f(p.uniformLocation("viewport"),width,height)
        gl.glUniform1f(p.uniformLocation("focalPixels"),height/(2*tan(radians(fov/2))))
        gl.glUniform1i(p.uniformLocation("detail"),self.quality)
        gl.glUniform1i(p.uniformLocation("anchorIndex"),self.anchor_index)
        apparent = (height*self.anchor.radius/(2*tan(radians(FOV/2))*self.orbit.distance)
                    if self.anchor else 0.)
        gl.glUniform1f(p.uniformLocation("anchorPixels"),apparent)
        elapsed = perf_counter()-self.running_since if self.running_since is not None else 0.
        gl.glUniform1f(p.uniformLocation("seconds"),self.animation_time+elapsed)
        loc = p.uniformLocation("diskPass")
        gl.glUniform1i(loc,0)
        gl.glDrawArrays(GL_POINTS,ENV_COUNTS[-1],len(self.volume.stars))
        gl.glEnable(0x0B71)
        gl.glClear(0x0100)  # GL_DEPTH_BUFFER_BIT
        gl.glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        gl.glUniform1i(loc,1)
        gl.glDrawArrays(GL_POINTS,ENV_COUNTS[-1],len(self.volume.stars))
        gl.glDisable(0x0B71)
        p.release()

    def set_motion(self,on):
        self.moving_surface = on
        self.sync_motion()

    def sync_motion(self):
        visible = self.isVisible() and not self.window().isMinimized() and not self.failure
        now = perf_counter()
        surface = visible and self.moving_surface and self.anchor is not None
        clouds = visible and self.moving_clouds and self.volume is not None
        if surface and self.running_since is None:
            self.running_since = now
        elif not surface and self.running_since is not None:
            self.animation_time += now-self.running_since
            self.running_since = None
        if clouds and self.cloud_since is None:
            self.cloud_since = now
        elif not clouds and self.cloud_since is not None:
            self.cloud_time += now-self.cloud_since
            self.cloud_since = None
        if surface or clouds:
            if not self.animation.isActive():
                self.animation.start()
        else:
            self.animation.stop()

    def hideEvent(self,event):
        super().hideEvent(event)
        self.flight.stop()
        self.sync_motion()

    def showEvent(self,event):
        super().showEvent(event)
        self.sync_motion()

    def move_camera(self, origin, destination):
        self.flight.stop()
        self.flight_from, self.flight_to = origin.copy(), destination.copy()
        if self.allow_flight and self.isVisible() and not self.window().isMinimized():
            self.orbit = origin.copy()
            self.flight.start()
        else:
            self.finish_flight()

    def advance_flight(self, value):
        if self.flight_from is not None:
            self.orbit = self.flight_from.towards(self.flight_to,value)
            self.camera_changed.emit()
            self.update()

    def finish_flight(self):
        self.orbit = self.flight_to.copy()
        self.camera_changed.emit()
        self.update()

    def focus_star(self,star,distances=4.3):
        self.flight.stop()
        self.anchor = star
        self.anchor_index = self.volume.stars.index(star)
        self.orbit = Orbit(distance=star.radius*distances,target=QVector3D(*star.position))
        self.sync_motion()
        self.camera_changed.emit()
        self.update()

    def set_volume(self, volume, reframe=True):
        self.volume = volume
        self.picker_state = self.picker = None
        self.pending_upload = True
        if self.anchor is not None and not reframe:
            self.anchor_index = volume.stars.index(self.anchor)
        if reframe:
            self.home()
        self.update()

    def home(self):
        self.flight.stop()
        if self.volume is None:
            self.set_scene(self.close_up)
        else:
            v = self.volume
            self.anchor = None
            self.anchor_index = -1
            self.orbit = Orbit(pitch=.87,target=QVector3D(*v.center))
            self.fit_view()
            self.sync_motion()

    def fit_view(self):
        """Fit actual projected positions while retaining the current viewing direction."""
        v = self.volume
        radial,right,up = self.orbit.basis()
        aspect = max(1,self.width())/max(1,self.height())
        slope = tan(radians(FOV/2))*.82
        distance = 2.
        for star in v.stars:
            delta = QVector3D(*star.position)-self.orbit.target
            horizontal = (abs(QVector3D.dotProduct(delta,right))+star.radius)/(aspect*slope)
            vertical = (abs(QVector3D.dotProduct(delta,up))+star.radius)/slope
            distance = max(distance,QVector3D.dotProduct(delta,radial)+max(horizontal,vertical))
        self.orbit.distance = v.stars[0].radius*7.8 if len(v.stars)==1 else distance
        self.camera_changed.emit()
        self.update()

    def pan_map(self,dx,dy):
        scale = 2*self.orbit.distance*tan(radians(FOV/2))/max(1,self.height())
        self.orbit.target += QVector3D(-dx*scale,0,-dy*scale)

    def zoom_by(self, amount):
        self.flight.stop()
        single = self.volume.stars[0] if self.volume is not None and len(self.volume.stars)==1 else None
        focus = self.anchor or single
        minimum = focus.radius*1.55 if focus is not None else .025
        limits = None if self.volume is None else (minimum,max(160.,self.volume.extent*7))
        self.orbit.zoom(amount,self.close_up,limits)
        self.camera_changed.emit()

    def set_scene(self, close_up):
        self.close_up = close_up
        self.orbit = Orbit(distance=3.75) if close_up else Orbit()
        self.update()

    def set_quality(self, index):
        self.quality = index
        self.animation.setInterval((67,41,33)[index])
        self.update()

    def star_at(self,pos):
        if self.volume is None:
            return None
        o = self.orbit
        state = (id(self.volume),self.map_mode,self.anchor_index,self.width(),self.height(),o.yaw,o.pitch,o.distance,o.target.toTuple())
        if state!=self.picker_state:
            self.picker = StarPicker(self)
            self.picker_state = state
        return self.picker.at(pos)

    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.LeftButton and self.volume is not None:
            self.dragged = True
            star = self.star_at(event.position())
            if star is not None:
                self.activated.emit(star)
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def leaveEvent(self,event):
        self.hovered.emit(None)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self.flight.stop()
        if event.button() in (Qt.LeftButton,Qt.RightButton):
            self.setFocus()
            self.last_pointer = self.pressed_at = event.position()
            self.dragged = False
            event.accept()

    def mouseMoveEvent(self, event):
        if self.last_pointer is None:
            if self.volume is not None and not event.buttons():
                self.hovered.emit(self.star_at(event.position()))
            return
        if self.pressed_at is not None and (event.position()-self.pressed_at).manhattanLength()>=4:
            self.dragged = True
        delta = event.position()-self.last_pointer
        self.last_pointer = event.position()
        if self.map_mode and self.anchor is None:
            self.pan_map(delta.x(),delta.y())
        elif event.buttons() & Qt.RightButton:
            self.orbit.pan(delta.x(),delta.y(),self.height())
        elif event.buttons() & Qt.LeftButton:
            self.orbit.rotate(delta.x(),delta.y())
        self.camera_changed.emit()
        self.update()

    def mouseReleaseEvent(self, event):
        if self.pressed_at is not None and not self.dragged and event.button()==Qt.LeftButton and self.volume is not None:
            self.picked.emit(self.star_at(event.position()))
        self.last_pointer = self.pressed_at = None
        event.accept()

    def wheelEvent(self, event):
        amount = event.angleDelta().y()/120 or event.pixelDelta().y()/60
        self.zoom_by(amount)
        self.update()
        event.accept()

    def keyPressEvent(self, event):
        self.flight.stop()
        key = event.key()
        turns = {Qt.Key_Left:(-12,0),Qt.Key_Right:(12,0),Qt.Key_Up:(0,10),Qt.Key_Down:(0,-10)}
        if key == Qt.Key_Home and self.volume is not None:
            self.panorama_requested.emit()
        elif key == Qt.Key_Home:
            self.home()
        elif key in turns:
            dx, dy = turns[key]
            if self.map_mode and self.anchor is None:
                self.pan_map(dx,dy)
            elif event.modifiers() & Qt.ShiftModifier:
                self.orbit.pan(dx,dy,self.height())
            else:
                self.orbit.rotate(dx,dy)
        elif key in (Qt.Key_Plus,Qt.Key_Equal,Qt.Key_Minus):
            self.zoom_by(-1 if key==Qt.Key_Minus else 1)
        else:
            super().keyPressEvent(event)
            return
        self.camera_changed.emit()
        self.update()
