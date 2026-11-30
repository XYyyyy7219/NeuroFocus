"""Modeless, optional laboratory window owned by the 2D sky."""
from PySide6.QtCore import Qt, QTimer, QSignalBlocker, QEvent
from PySide6.QtGui import QVector3D, QShortcut, QKeySequence
from .cosmos_search import ArchiveSearch
from .cosmos_catalog import Catalog, FORMS
from .cosmos_volume import Volume
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QStackedWidget, QVBoxLayout, QFrame, QWidget, QTextBrowser, QMenu)
from .cosmos_preview import CosmosView


class CosmosDialog(QDialog):
    def __init__(self, parent, rows=None, tags=None):
        super().__init__(parent)
        self.archive_mode = rows is not None
        self.catalog = None
        self.full_rows = None
        self.full_catalog = None
        self.labels = []
        self.star_index = 0
        self.subject_colors = False
        self.panel_key = None
        self.selected_key = None
        self.hover_key = None
        self.scope = ()
        self.cameras = {}
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle("NeuroFocus · 学习宇宙")
        self.resize(1000,710)
        self.setMinimumSize(660,430)
        self.setStyleSheet("""
            QDialog {background:#0c121c;}
            QLabel {color:#afbac6;background:transparent;}
            QLabel#title {font-size:19px;font-weight:600;color:#e9dfcf;}
            QPushButton,QComboBox {background:#182330;color:#d8dfe4;border:1px solid #34404d;
                border-radius:5px;padding:4px 9px;min-height:21px;}
            QPushButton:hover {background:#24313e;}
            QComboBox QAbstractItemView {color:#dbe1e6;background:#1c2632;}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        self.top = QWidget()
        header = QHBoxLayout(self.top)
        header.setContentsMargins(14,9,14,9)
        title = QLabel("学习宇宙" if self.archive_mode else "三维星图")
        title.setObjectName("title")
        header.addWidget(title)
        self.scene = QComboBox()
        self.scene.setAccessibleName("学科视野" if self.archive_mode else "模拟场景")
        if not self.archive_mode:
            self.scene.addItems(["旋臂星系","恒星近景"])
        header.addWidget(self.scene)
        self.topic = QComboBox()
        self.topic.setAccessibleName("主题星团")
        self.topic.setMaximumWidth(180)
        self.topic.hide()
        header.addWidget(self.topic)
        self.up = QPushButton("上一级")
        self.up.setToolTip("返回上一级（Esc）")
        self.up.clicked.connect(self.ascend)
        self.up.hide()
        header.addWidget(self.up)
        header.addStretch()
        self.search = QPushButton("定位")
        self.search.setToolTip("搜索学科、主题或日志（Ctrl+F）")
        self.search.clicked.connect(self.find_target)
        header.addWidget(self.search)
        self.search.setVisible(self.archive_mode)
        self.observe = QPushButton("观测恒星")
        self.observe.clicked.connect(self.observe_star)
        self.motion = QPushButton("星面动态")
        self.motion.setCheckable(True)
        for control in (self.observe,self.motion):
            header.addWidget(control)
            control.setVisible(self.archive_mode)
        self.quality = QComboBox()
        self.quality.setAccessibleName("预览画质")
        self.quality.addItems(["低画质","中画质","高画质"])
        self.quality.setCurrentIndex(1)
        header.addWidget(self.quality)
        self.reset = QPushButton("复位视角")
        header.addWidget(self.reset)
        self.back = QPushButton("返回二维")
        self.back.clicked.connect(self.close)
        header.addWidget(self.back)
        self.options = QPushButton("视图")
        self.options.setAccessibleName("探索视图选项")
        self.options_menu = QMenu(self.options)
        self.options.setMenu(self.options_menu)
        if self.archive_mode:
            for label,handler in (("俯视地图",self.toggle_map),("使用学科颜色",self.toggle_colors)):
                action = self.options_menu.addAction(label)
                action.setCheckable(True)
                action.toggled.connect(handler)
            self.options_menu.addAction("筛选学科与日期",lambda:parent.filters(parent=self))
            self.options_menu.addAction("导出当前视野 PNG",self.save_image)
            self.options_menu.addAction("导出全部学习记录…",parent.h.w.stats.export)
            camera_menu = self.options_menu.addMenu("镜头过渡")
            for duration,name in ((0,"即时"),(180,"快速"),(300,"标准"),(550,"缓慢")):
                camera_menu.addAction(name,lambda checked=False,ms=duration:self.set_flight_speed(ms))
            self.reduce_motion = self.options_menu.addAction("减少动态效果")
            self.reduce_motion.setCheckable(True)
            self.reduce_motion.setChecked(parent.h.w.ctrl.settings.sky_low_motion)
            self.reduce_motion.toggled.connect(self.set_reduced_motion)
            self.cloud_action = self.options_menu.addAction("星云缓慢流动")
            self.cloud_action.setCheckable(True)
            self.cloud_action.setChecked(parent.h.w.ctrl.settings.cosmos_cloud_motion)
            self.cloud_action.setEnabled(not self.reduce_motion.isChecked())
            self.cloud_action.toggled.connect(self.set_cloud_motion)
        self.options_menu.addAction("全屏探索　F11",self.toggle_fullscreen)
        self.options_menu.addAction("纯净观测　F9",self.toggle_clean)
        for index,label in enumerate(("低画质","中画质","高画质")):
            self.options_menu.addAction(label,lambda checked=False,q=index:self.quality.setCurrentIndex(q))
        self.options_menu.addAction("复位视角",lambda:self.view.home())
        self.options_menu.addAction("返回二维",self.close)
        if self.archive_mode:
            for control in (self.reset,self.quality,self.back):
                control.hide()
            header.addWidget(self.options)
        layout.addWidget(self.top)
        self.canvas = QStackedWidget()
        self.view = CosmosView()
        self.canvas.addWidget(self.view)
        self.marker = QLabel(self.view)
        self.marker.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.marker.setTextFormat(Qt.PlainText)
        self.marker.setStyleSheet("background:#182431;color:#f2ddba;padding:3px 6px;border-radius:4px;")
        self.marker.hide()
        self.view.hovered.connect(self.hover_star)
        self.view.picked.connect(self.select_star)
        self.view.activated.connect(self.enter_star)
        self.view.camera_changed.connect(self.reposition_labels)
        self.motion.toggled.connect(self.view.set_motion)
        self.error = QLabel()
        self.error.setStyleSheet("QLabel { background-color:#101820; color:#e6ebef; padding:28px; font-size:15px; }")
        self.error.setWordWrap(True)
        self.error.setAlignment(Qt.AlignCenter)
        self.error.setTextFormat(Qt.PlainText)
        self.canvas.addWidget(self.error)
        self.body = QHBoxLayout()
        self.body.setSpacing(0)
        self.body.addWidget(self.canvas,1)
        self.panel = QFrame()
        self.panel.setMaximumWidth(292)
        self.panel.setMinimumWidth(215)
        col = QVBoxLayout(self.panel)
        col.setContentsMargins(14,10,14,10)
        col.addWidget(QLabel("学习档案"))
        self.note = QTextBrowser()
        self.note.setOpenLinks(False)
        self.note.setStyleSheet("background:transparent;color:#d8dce3;border:0;")
        col.addWidget(self.note)
        self.edit_note = QPushButton()
        self.edit_note.clicked.connect(self.edit_current)
        col.addWidget(self.edit_note)
        jump = QPushButton("查看当天时间轴")
        jump.clicked.connect(self.jump_time)
        col.addWidget(jump)
        calendar = QPushButton("查看当日学习日历")
        calendar.clicked.connect(self.jump_calendar)
        col.addWidget(calendar)
        self.body.addWidget(self.panel)
        self.panel.hide()
        layout.addLayout(self.body,1)
        self.bottom = QWidget()
        footer = QHBoxLayout(self.bottom)
        footer.setContentsMargins(14,6,14,7)
        self.source = QLabel()
        self.source.setTextFormat(Qt.PlainText)
        footer.addWidget(self.source)
        footer.addStretch()
        footer.addWidget(QLabel("星点为活动　弧光为日志　云气为背景"
                               if self.archive_mode else "左拖旋转   右拖平移   滚轮缩放"))
        self.fold = QPushButton("学习档案")
        self.fold.setCheckable(True)
        self.fold.toggled.connect(self.sync_panel)
        footer.addWidget(self.fold)
        self.fold.hide()
        layout.addWidget(self.bottom)
        self.evolution = None
        if self.archive_mode:
            from .cosmos_evolution import Evolution
            self.evolution = Evolution(parent.h)
            layout.addWidget(self.evolution)
        self.clean = False
        self.leave_clean = QPushButton("退出纯净观测",self.view)
        self.leave_clean.move(12,12)
        self.leave_clean.clicked.connect(self.toggle_clean)
        self.leave_clean.hide()
        self.view.panorama_requested.connect(self.panorama)
        self.topic.currentIndexChanged.connect(self.choose_topic)
        self.scene.currentIndexChanged.connect(self.set_scene)
        self.quality.currentIndexChanged.connect(self.view.set_quality)
        self.reset.clicked.connect(self.view.home)
        self.view.failed.connect(self.show_failure, Qt.QueuedConnection)
        if self.archive_mode:
            for seq,fn in (("Ctrl+F",self.find_target),("F",self.focus_selected),("F9",self.toggle_clean),("F11",self.toggle_fullscreen)):
                shortcut = QShortcut(QKeySequence(seq),self)
                shortcut.activated.connect(fn)
            settings = parent.h.w.ctrl.settings
            self.quality.setCurrentIndex(settings.cosmos_quality)
            self.view.moving_clouds = settings.cosmos_cloud_motion and not settings.sky_low_motion
            self.view.flight.setDuration(settings.cosmos_flight_ms)
            self.view.allow_flight = not settings.sky_low_motion and settings.cosmos_flight_ms>0
            self.quality.currentIndexChanged.connect(lambda i:parent.h.w.configure(cosmos_quality=i))
            self.refresh_archive(rows,tags)
        else:
            self.set_scene(0)

    def set_flight_speed(self,ms):
        self.parent().h.w.configure(cosmos_flight_ms=ms)
        self.view.flight.setDuration(ms)
        self.view.allow_flight = ms>0 and not self.reduce_motion.isChecked()

    def set_cloud_motion(self,on):
        self.parent().h.w.configure(cosmos_cloud_motion=on)
        self.view.moving_clouds = on and not self.reduce_motion.isChecked()
        self.view.sync_motion()

    def set_reduced_motion(self,on):
        self.parent().low_motion(on)
        self.view.allow_flight = not on and self.view.flight.duration()>0
        self.cloud_action.setEnabled(not on)
        self.view.moving_clouds = self.cloud_action.isChecked() and not on
        self.view.sync_motion()
        if on:
            self.view.flight.stop()
            self.motion.setChecked(False)
        self.reposition_labels()

    def toggle_map(self,checked):
        self.view.flight.stop()
        self.view.map_mode = checked
        self.reposition_labels()
        self.view.update()

    def toggle_colors(self,checked):
        self.subject_colors = checked
        self.load_volume(False)

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showMaximized() if self.was_maximized else self.showNormal()
        else:
            self.was_maximized = self.isMaximized()
            self.showFullScreen()

    def toggle_clean(self):
        if self.canvas.currentWidget() is self.error:
            return
        self.clean = not self.clean
        self.top.setVisible(not self.clean)
        self.bottom.setVisible(not self.clean)
        if self.evolution:
            self.evolution.setVisible(not self.clean)
        self.leave_clean.setVisible(self.clean)
        self.leave_clean.raise_()
        self.sync_panel()
        self.reposition_labels()
        self.view.setFocus()

    def sync_panel(self):
        star = self.view.anchor
        self.panel_key = star.key if star else None
        self.fold.setVisible(star is not None)
        show = star is not None and self.fold.isChecked() and not self.clean
        self.panel.setVisible(show)
        if show:
            self.note.setHtml(self.parent().activity_html(star.activity))
            self.edit_note.setText("编辑学习日志" if any(star.activity.note) else "写一条学习日志")

    def edit_current(self):
        star = self.view.anchor
        if star is None:
            return
        from .archive_widgets import JournalEditor
        archive = self.parent().h
        JournalEditor(self,archive.db,star.activity,archive.tags[star.activity.tag].name).exec()
        archive.refresh(True)
        if star.key in self.catalog.stars and self.view.anchor is None:
            self.locate("star",star.key)

    def save_image(self):
        from PySide6.QtWidgets import QFileDialog,QMessageBox
        path,_ = QFileDialog.getSaveFileName(self,"导出当前三维视野","学习宇宙.png","PNG (*.png)")
        if path and not self.view.grabFramebuffer().save(path,"PNG"):
            QMessageBox.warning(self,"导出失败","请检查保存位置。")

    def jump_calendar(self):
        from datetime import date
        star = self.view.anchor
        if star is None:
            return
        w = self.parent().h.w
        day = date.fromisoformat(star.activity.day)
        w.navigate(1)
        cal = w.stats.calendar
        w.stats.tabs.setCurrentWidget(cal)
        if cal.filter is not None and star.activity.tag not in cal.filter:
            cal.filter = None
        if not cal.grid.first<=day<=cal.grid.last:
            cal.year.setValue(day.year)
            cal.mode.setCurrentIndex(3)
        cal.refresh()
        cal.pick(day)
        self.close()

    def jump_time(self):
        archive = self.parent().h
        star = self.view.anchor
        if star is not None and star.key in archive.items:
            archive.select(star.key)
            archive.jump_time()
            self.close()

    def find_target(self):
        search = ArchiveSearch(self)
        if search.exec() and search.result:
            self.locate(*search.result)
        search.deleteLater()

    def locate(self,kind,key):
        if kind=="scope":
            self.navigate(key)
            return
        star = self.catalog.stars.get(key)
        if star is None:
            return
        scope = (star.activity.tag,star.topic) if star.topic else (star.activity.tag,)
        self.navigate(scope)
        # A shortcut through an unvisited scope should return to its fitted view.
        if self.view.flight.state()==self.view.flight.State.Running:
            self.view.flight.stop()
            self.view.finish_flight()
        self.enter_star(star)

    def select_star(self,star):
        self.selected_key = star.key if star else None
        self.reposition_labels()

    def hover_star(self,star):
        key = star.key if star else None
        if key!=self.hover_key:
            self.hover_key = key
            self.reposition_labels()

    def focus_selected(self):
        star = self.catalog.stars.get(self.selected_key)
        if star and not self.view.anchor:
            self.enter_star(star)

    def valid_scope(self,scope):
        if len(scope)==2:
            return scope in self.catalog.topics
        return not scope or scope[0] in self.catalog.galaxies

    def set_selectors(self):
        tag = self.scope[0] if self.scope else None
        with QSignalBlocker(self.scene):
            self.scene.setCurrentIndex(max(0,self.scene.findData(tag)) if tag is not None else 0)
        with QSignalBlocker(self.topic):
            self.topic.clear()
            self.topic.addItem("全部主题",None)
            for _,name in sorted(key for key in self.catalog.topics if key[0]==tag):
                self.topic.addItem(name,name)
            if len(self.scope)==2:
                self.topic.setCurrentIndex(self.topic.findData(self.scope[1]))
        self.topic.setVisible(self.topic.count()>1)

    def navigate(self,scope,*,restore=False):
        if not self.valid_scope(scope):
            return
        view = self.view
        origin = view.orbit.copy()
        if view.anchor is None:
            self.cameras[self.scope] = origin
        self.scope = scope
        self.selected_key = self.hover_key = None
        self.set_selectors()
        self.load_volume(True)
        destination = self.cameras.get(scope,view.orbit) if restore else view.orbit
        view.move_camera(origin,destination)

    def choose_topic(self):
        if self.scope:
            name = self.topic.currentData()
            self.navigate((self.scope[0],name) if name else self.scope[:1],restore=name is None)

    def ascend(self):
        if self.view.anchor is not None:
            self.navigate(self.scope,restore=True)
        elif self.scope:
            self.navigate(self.scope[:-1],restore=True)
        else:
            self.close()

    def panorama(self):
        self.navigate(())

    def keyPressEvent(self,event):
        if self.archive_mode and event.key()==Qt.Key_Escape:
            if self.clean:
                self.toggle_clean()
            elif self.view.anchor is not None or self.scope:
                self.ascend()
            elif self.isFullScreen():
                self.toggle_fullscreen()
            else:
                self.close()
            event.accept()
        else:
            super().keyPressEvent(event)

    def refresh_archive(self,rows,tags,*,all_rows=None):
        if not self.archive_mode or self.canvas.currentWidget() is self.error:
            return
        first = self.catalog is None or not self.catalog.stars
        old = self.scope
        if all_rows is None:
            all_rows = getattr(self.parent().h,"sky_rows",rows)
        if all_rows is not self.full_rows:
            self.full_rows = all_rows
            self.full_catalog = Catalog.project(all_rows,tags)
        self.catalog = self.full_catalog if len(rows)==len(all_rows) else self.full_catalog.for_activities(rows)
        if self.evolution:
            self.evolution.sync()
        with QSignalBlocker(self.scene):
            self.scene.clear()
            self.scene.addItem("宇宙全景",None)
            for key,g in sorted(self.catalog.galaxies.items()):
                self.scene.addItem(g.name+(" · 已归档" if g.archived else ""),key)
        self.cameras = {key:value for key,value in self.cameras.items() if self.valid_scope(key)}
        while not self.valid_scope(self.scope):
            self.scope = self.scope[:-1]
        self.set_selectors()
        self.load_volume(first or self.scope!=old)

    def load_volume(self,reframe):
        key = self.scene.currentData()
        name = self.scope[1] if len(self.scope)==2 else None
        v = Volume.build(self.catalog,key,name,self.subject_colors)
        old = self.view.anchor
        if old and not reframe:
            updated = self.catalog.stars.get(old.key)
            if updated is None or (key is not None and updated.activity.tag!=key) or (name and name!=updated.topic):
                reframe = True
            else:
                self.view.orbit.target += QVector3D(*updated.position)-QVector3D(*old.position)
                self.view.anchor = updated
        visible_keys = {s.key for s in v.stars}
        if self.selected_key not in visible_keys:
            self.selected_key = None
        self.hover_key = None
        self.view.set_volume(v,reframe)
        self.observe.setEnabled(bool(v.stars))
        self.rebuild_labels(key)
        self.star_index = self.view.anchor_index+1 if self.view.anchor is not None else 0
        origin = "隔离演示档案" if self.parent().property("fixture") else "学习档案"
        if not v.stars:
            self.source.setText(origin+" · 当前范围还没有学习活动")
        else:
            prefix = FORMS[self.catalog.galaxies[key].form] if key is not None else f"{len(self.catalog.galaxies)} 个学科"
            self.source.setText(f"{origin} · {name or prefix} · {len(v.stars):,} 次活动")
        self.scope_summary = self.source.text()
        self.sync_panel()
        self.reposition_labels()
        self.view.setFocus()

    def observe_star(self):
        stars = self.view.volume.stars
        if stars:
            star = stars[self.star_index%len(stars)]
            self.star_index += 1
            self.enter_star(star)

    def enter_star(self,star):
        self.selected_key = star.key
        self.hover_key = None
        origin = self.view.orbit.copy()
        if self.view.anchor is None:
            self.cameras[self.scope] = origin
        self.view.focus_star(star)
        self.fold.setChecked(True)
        self.sync_panel()
        self.view.move_camera(origin,self.view.orbit)
        self.view.setFocus()

    def rebuild_labels(self,tag):
        for widget,_ in self.labels:
            widget.hide()
            widget.deleteLater()
        self.labels = []
        if len(self.scope)==2:
            return
        if tag is None:
            entries = [((k,),g.name,g.center,len(self.catalog.by_tag[k])) for k,g in self.catalog.galaxies.items()]
        else:
            counts = {}
            for s in self.catalog.by_tag[tag]:
                counts[s.topic] = counts.get(s.topic,0)+1
            entries = [(k,k[1],pos,counts[k[1]]) for k,pos in self.catalog.topics.items() if k[0]==tag]
        for scope,name,center,count in sorted(entries,key=lambda e:-e[3])[:24]:
            widget = QPushButton(name[:22]+"  ·  "+str(count),self.view)
            widget.setAccessibleName(name)
            widget.clicked.connect(lambda _,path=scope:self.navigate(path))
            widget.setStyleSheet("color:#c9c5b9;background:rgba(12,18,28,145);padding:1px 4px;font-size:11px;")
            widget.adjustSize()
            self.labels.append((widget,QVector3D(*center)))

    def reposition_labels(self):
        star = self.view.anchor
        if self.archive_mode:
            if (star.key if star else None)!=self.panel_key:
                self.sync_panel()
            self.observe.setText("下一颗" if star else "观测恒星")
            self.up.setVisible(bool(self.scope) or star is not None)
            self.motion.setEnabled(star is not None and not self.reduce_motion.isChecked())
            if star:
                a = star.activity
                label = star.topic or self.catalog.galaxies[a.tag].name
                self.source.setText(f"{a.day}  ·  {label}  ·  {a.ms/60000:.1f} 分钟  ·  {a.mode_name}")
            elif self.view.volume is not None and hasattr(self,"scope_summary"):
                self.source.setText(self.scope_summary)
        mark = self.catalog.stars.get(self.hover_key or self.selected_key) if self.catalog else None
        self.marker.hide()
        if not self.labels and not mark:
            return
        width,height = self.view.width(),self.view.height()
        mat = self.view.projection()
        occupied = []
        if mark and not star and not self.clean:
            p = mat.map(QVector3D(*mark.position))
            if -1.<p.z()<1. and abs(p.x())<1. and abs(p.y())<1.:
                a = mark.activity
                title = mark.topic or self.catalog.galaxies[a.tag].name
                journal = "  ·  有日志" if any(a.note) else ""
                self.marker.setText(f"{title[:26]}  ·  {a.day}  ·  {a.ms/60000:.1f} 分钟{journal}")
                self.marker.adjustSize()
                self.marker.move(max(0,min(width-self.marker.width(),round((1+p.x())*width*.5)+8)),
                                 max(0,min(height-self.marker.height(),round((1-p.y())*height*.5)+8)))
                self.marker.show()
                self.marker.raise_()
                occupied.append(self.marker.geometry())
        for widget,center in self.labels:
            p = mat.map(center)
            single = self.view.volume is not None and len(self.view.volume.stars)==1
            gap = (self.view.volume.stars[0].radius*height/(.728*self.view.orbit.distance)+8
                   if single else 10)
            widget.move(round((1+p.x())*width*.5+7),round((1-p.y())*height*.5+gap))
            rect = widget.geometry()
            show = (not self.clean and not star and -1.<p.z()<1. and self.view.rect().contains(rect)
                    and not any(rect.intersects(other) for other in occupied))
            widget.setVisible(show)
            if show: occupied.append(rect)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.archive_mode:
            QTimer.singleShot(0,self,self.reposition_labels)

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.WindowStateChange and hasattr(self,"view"):
            self.view.sync_motion()
            if self.isMinimized() and getattr(self,"evolution",None):
                self.evolution.stop()
            elif event.oldState() & Qt.WindowMinimized:
                QTimer.singleShot(0,self,self.refresh_restored_view)

    def refresh_restored_view(self):
        if self.isMinimized() or not self.isVisible() or self.canvas.currentWidget() is not self.view:
            return
        self.view.update()
        self.update()
        self.windowHandle().requestUpdate()

    def set_scene(self, index):
        if self.archive_mode:
            tag = self.scene.currentData()
            self.navigate((tag,) if tag is not None else (),restore=tag is None)
            return
        self.view.set_scene(index == 1)
        self.source.setText("模拟星面 · 渲染实验" if index else "模拟星系 · 10,000 个测试星点")
        self.view.setFocus()

    def showEvent(self,event):
        super().showEvent(event)
        if self.archive_mode and not getattr(self,"laid_out",False):
            self.laid_out = True
            QTimer.singleShot(0,self,self.view.home)
        QTimer.singleShot(300,self,self.check_graphics)

    def check_graphics(self):
        if self.isVisible() and not self.isMinimized() and not self.view.isValid():
            self.show_failure("当前图形环境未能创建桌面 OpenGL 3.3 视口。")

    def show_failure(self,reason):
        if self.clean:
            self.toggle_clean()
        self.view.flight.stop()
        self.canvas.setCurrentWidget(self.error)
        self.panel.hide()
        self.bottom.hide()
        self.back.show()
        self.back.setFocus()
        if self.evolution:
            self.evolution.stop()
            self.evolution.hide()
        self.error.setText("此设备暂时无法显示三维预览。可点击“返回二维”继续查看学习星图。\n"+reason[:380])
        for control in (self.scene,self.topic,self.reset,self.quality,self.observe,self.motion,self.search,self.options,self.up):
            control.hide()
            control.setEnabled(False)
