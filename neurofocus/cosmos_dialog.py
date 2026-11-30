"""Modeless, optional laboratory window owned by the 2D sky."""
from PySide6.QtCore import Qt, QTimer, QSignalBlocker, QEvent
from PySide6.QtGui import QVector3D
from .cosmos_catalog import Catalog, FORMS
from .cosmos_volume import Volume
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QStackedWidget, QVBoxLayout)
from .cosmos_preview import CosmosView


class CosmosDialog(QDialog):
    def __init__(self, parent, rows=None, tags=None):
        super().__init__(parent)
        self.archive_mode = rows is not None
        self.catalog = None
        self.labels = []
        self.star_index = 0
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
        header = QHBoxLayout()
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
        layout.addLayout(header)
        self.canvas = QStackedWidget()
        self.view = CosmosView()
        self.canvas.addWidget(self.view)
        self.view.camera_changed.connect(self.reposition_labels)
        self.motion.toggled.connect(self.view.set_motion)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setAlignment(Qt.AlignCenter)
        self.error.setTextFormat(Qt.PlainText)
        self.canvas.addWidget(self.error)
        layout.addWidget(self.canvas,1)
        footer = QHBoxLayout()
        footer.setContentsMargins(14,6,14,7)
        self.source = QLabel()
        self.source.setTextFormat(Qt.PlainText)
        footer.addWidget(self.source)
        footer.addStretch()
        footer.addWidget(QLabel("亮点为活动，云气为尘埃    ·    左拖旋转   右拖平移   滚轮缩放"
                               if self.archive_mode else "左拖旋转   右拖平移   滚轮缩放"))
        layout.addLayout(footer)
        self.view.panorama_requested.connect(self.panorama)
        self.topic.currentIndexChanged.connect(self.choose_topic)
        self.scene.currentIndexChanged.connect(self.set_scene)
        self.quality.currentIndexChanged.connect(self.view.set_quality)
        self.reset.clicked.connect(self.view.home)
        self.view.failed.connect(self.show_failure, Qt.QueuedConnection)
        if self.archive_mode:
            self.view.allow_flight = not parent.h.w.ctrl.settings.sky_low_motion
            self.refresh_archive(rows,tags)
        else:
            self.set_scene(0)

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

    def reject(self):
        if self.archive_mode and (self.scope or self.view.anchor is not None):
            self.ascend()
        else:
            super().reject()

    def refresh_archive(self,rows,tags):
        if not self.archive_mode:
            return
        first = self.catalog is None or not self.catalog.stars
        old = self.scope
        self.catalog = Catalog.project(rows,tags)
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
        v = Volume.build(self.catalog,key,name)
        old = self.view.anchor
        if old and not reframe:
            updated = self.catalog.stars.get(old.key)
            if updated is None or (key is not None and updated.activity.tag!=key) or (name and name!=updated.topic):
                reframe = True
            else:
                self.view.orbit.target += QVector3D(*updated.position)-QVector3D(*old.position)
                self.view.anchor = updated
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
        self.reposition_labels()
        self.view.setFocus()

    def observe_star(self):
        stars = self.view.volume.stars
        if stars:
            star = stars[self.star_index%len(stars)]
            self.star_index += 1
            self.enter_star(star)

    def enter_star(self,star):
        origin = self.view.orbit.copy()
        if self.view.anchor is None:
            self.cameras[self.scope] = origin
        self.view.focus_star(star)
        self.view.move_camera(origin,self.view.orbit)
        self.view.setFocus()

    def rebuild_labels(self,tag):
        for widget,_ in self.labels:
            widget.hide()
            widget.deleteLater()
        self.labels = []
        if tag is not None:
            return
        for key,galaxy in list(self.catalog.galaxies.items())[:24]:
            members = self.catalog.by_tag[key]
            center = tuple(sum(s.position[i] for s in members)/len(members) for i in range(3))
            widget = QLabel(galaxy.name+"  ·  "+str(len(members)),self.view)
            widget.setTextFormat(Qt.PlainText)
            widget.setAttribute(Qt.WA_TransparentForMouseEvents)
            widget.setStyleSheet("color:#c9c5b9;background:rgba(12,18,28,145);padding:1px 4px;font-size:11px;")
            widget.adjustSize()
            self.labels.append((widget,QVector3D(*center)))

    def reposition_labels(self):
        star = self.view.anchor
        if self.archive_mode:
            self.observe.setText("下一颗" if star else "观测恒星")
            self.up.setVisible(bool(self.scope) or star is not None)
            self.motion.setEnabled(star is not None)
            if star:
                a = star.activity
                label = star.topic or self.catalog.galaxies[a.tag].name
                self.source.setText(f"{a.day}  ·  {label}  ·  {a.ms/60000:.1f} 分钟  ·  {a.mode_name}")
            elif self.view.volume is not None and hasattr(self,"scope_summary"):
                self.source.setText(self.scope_summary)
        if not self.labels:
            return
        width,height = self.view.width(),self.view.height()
        mat = self.view.orbit.matrix(width,height)
        occupied = []
        for widget,center in self.labels:
            p = mat.map(center)
            single = self.view.volume is not None and len(self.view.volume.stars)==1
            gap = (self.view.volume.stars[0].radius*height/(.728*self.view.orbit.distance)+8
                   if single else 10)
            widget.move(round((1+p.x())*width*.5+7),round((1-p.y())*height*.5+gap))
            rect = widget.geometry()
            show = (not star and -1.<p.z()<1. and self.view.rect().contains(rect)
                    and not any(rect.intersects(other) for other in occupied))
            widget.setVisible(show)
            if show: occupied.append(rect)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.labels:
            QTimer.singleShot(0,self,self.reposition_labels)

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.WindowStateChange and hasattr(self,"view"):
            self.view.sync_motion()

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
        self.canvas.setCurrentWidget(self.error)
        self.error.setText("此设备暂时无法显示三维预览。可点击“返回二维”继续查看学习星图。\n"+reason[:380])
        for control in (self.scene,self.reset,self.quality):
            control.setEnabled(False)
