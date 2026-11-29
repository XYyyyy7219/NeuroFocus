"""Opt-in OpenGL technical preview. All displayed bodies are synthetic samples."""
from math import radians, tan
from time import perf_counter

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QSurfaceFormat, QVector3D
from PySide6.QtOpenGL import QOpenGLBuffer, QOpenGLShader, QOpenGLShaderProgram, QOpenGLVertexArrayObject
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from shiboken6 import delete

from .cosmos_scene import DUST_COUNTS, ENV_COUNTS, FOV, Orbit, SAMPLE_COUNT, STRIDE, sample_volume
from . import cosmos_shaders as shaders

GL_POINTS, GL_TRIANGLES, GL_FLOAT = 0, 4, 0x1406
GL_BLEND, GL_PROGRAM_POINT_SIZE = 0x0BE2, 0x8642
GL_ONE, GL_ONE_MINUS_SRC_COLOR, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA = 1, 0x0301, 0x0302, 0x0303


class CosmosView(QOpenGLWidget):
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        fmt = QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(QSurfaceFormat.CoreProfile)
        fmt.setSamples(0)
        self.setFormat(fmt)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName("三维实验视口")
        self.orbit = Orbit()
        self.quality = 1
        self.close_up = False
        self.volume = None
        self.pending_upload = False
        self.frames = 0
        self.backend = ""
        self.failure = ""
        self.programs = {}
        self.buffer = self.vao = None
        self.last_pointer = None
        self.init_ms = 0.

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
            for name, vertex, fragment in (
                ("points", shaders.POINT_VERTEX, shaders.POINT_FRAGMENT),
                ("sky", shaders.SCREEN_VERTEX, shaders.SKY_FRAGMENT),
                ("surface", shaders.SCREEN_VERTEX, shaders.SURFACE_FRAGMENT),
            ):
                program = QOpenGLShaderProgram(self)
                self.programs[name] = program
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
            for index, offset, size in ((0,0,3),(1,3,3),(2,6,1)):
                points.enableAttributeArray(index)
                points.setAttributeBuffer(index, GL_FLOAT, offset*4, size, STRIDE*4)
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
        if self.buffer:
            self.buffer.destroy()
        if self.vao:
            self.vao.destroy()
        for program in self.programs.values():
            delete(program)
        self.programs.clear()
        self.buffer = self.vao = None
        self.doneCurrent()

    def screen_pass(self, name, aspect):
        program = self.programs[name]
        program.bind()
        radial,right,up = self.orbit.basis()
        for key, value in (("radial",radial),("rightAxis",right),("upAxis",up)):
            program.setUniformValue(program.uniformLocation(key), value)
        self.gl.glUniform1f(program.uniformLocation("aspect"), aspect)
        if name == "surface":
            program.setUniformValue(program.uniformLocation("eye"), self.orbit.target+radial*self.orbit.distance)
            self.gl.glUniform1i(program.uniformLocation("detail"), self.quality)
        self.gl.glDrawArrays(GL_TRIANGLES,0,3)
        program.release()

    def paintGL(self):
        if self.failure or not self.vao:
            return
        dpr = self.devicePixelRatioF()
        width, height = max(1,round(self.width()*dpr)), max(1,round(self.height()*dpr))
        self.gl.glViewport(0,0,width,height)
        self.vao.bind()
        if self.pending_upload:
            self.buffer.bind()
            self.buffer.allocate(self.volume.payload,len(self.volume.payload))
            self.buffer.release()
            self.pending_upload = False
        self.gl.glDisable(GL_BLEND)
        self.screen_pass("sky",width/height)
        self.gl.glEnable(GL_BLEND)
        # Bounded accumulation protects the dense edge-on nucleus on an 8-bit target.
        self.gl.glBlendFunc(GL_ONE,GL_ONE_MINUS_SRC_COLOR)
        points = self.programs["points"]
        points.bind()
        points.setUniformValue(points.uniformLocation("viewProjection"), self.orbit.matrix(width,height))
        self.gl.glUniform1f(points.uniformLocation("focalPixels"), height/(2*tan(radians(FOV/2))))
        dust = points.uniformLocation("dust")
        self.gl.glUniform1i(dust, 0)
        self.gl.glDrawArrays(GL_POINTS, 0, ENV_COUNTS[self.quality])
        if not self.close_up:
            count = len(self.volume.stars) if self.volume is not None else SAMPLE_COUNT
            grains = (self.volume.dust_count*(self.quality+1)//3 if self.volume is not None
                      else DUST_COUNTS[self.quality])
            self.gl.glDrawArrays(GL_POINTS, ENV_COUNTS[-1], count)
            self.gl.glUniform1i(dust, 1)
            self.gl.glDrawArrays(GL_POINTS, ENV_COUNTS[-1]+count, grains)
        points.release()
        if self.close_up:
            self.gl.glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
            self.screen_pass("surface",width/height)
        self.gl.glDisable(GL_BLEND)
        self.vao.release()
        self.frames += 1

    def set_volume(self, volume, reframe=True):
        self.volume = volume
        self.pending_upload = True
        if reframe:
            self.home()
        self.update()

    def home(self):
        if self.volume is None:
            self.set_scene(self.close_up)
        else:
            v = self.volume
            distance = max(2.,v.extent*3.1)
            self.orbit = Orbit(distance=distance,target=QVector3D(*v.center))
            self.update()

    def zoom_by(self, amount):
        limits = None if self.volume is None else (.11,max(160.,self.volume.extent*7))
        self.orbit.zoom(amount,self.close_up,limits)

    def set_scene(self, close_up):
        self.close_up = close_up
        self.orbit = Orbit(distance=3.75) if close_up else Orbit()
        self.update()

    def set_quality(self, index):
        self.quality = index
        self.update()

    def mousePressEvent(self, event):
        if event.button() in (Qt.LeftButton,Qt.RightButton):
            self.setFocus()
            self.last_pointer = event.position()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.last_pointer is None:
            return
        delta = event.position()-self.last_pointer
        self.last_pointer = event.position()
        if event.buttons() & Qt.RightButton:
            self.orbit.pan(delta.x(),delta.y(),self.height())
        elif event.buttons() & Qt.LeftButton:
            self.orbit.rotate(delta.x(),delta.y())
        self.update()

    def mouseReleaseEvent(self, event):
        self.last_pointer = None
        event.accept()

    def wheelEvent(self, event):
        amount = event.angleDelta().y()/120 or event.pixelDelta().y()/60
        self.zoom_by(amount)
        self.update()
        event.accept()

    def keyPressEvent(self, event):
        key = event.key()
        turns = {Qt.Key_Left:(-12,0),Qt.Key_Right:(12,0),Qt.Key_Up:(0,10),Qt.Key_Down:(0,-10)}
        if key == Qt.Key_Home:
            self.home()
        elif key in turns:
            dx, dy = turns[key]
            if event.modifiers() & Qt.ShiftModifier:
                self.orbit.pan(dx,dy,self.height())
            else:
                self.orbit.rotate(dx,dy)
        elif key in (Qt.Key_Plus,Qt.Key_Equal,Qt.Key_Minus):
            self.zoom_by(-1 if key==Qt.Key_Minus else 1)
        else:
            super().keyPressEvent(event)
            return
        self.update()
