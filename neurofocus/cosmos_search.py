"""Keyboard-accessible lookup across the current archive, independent of camera scope."""
from PySide6.QtCore import Qt,QStringListModel,QTimer
from PySide6.QtWidgets import QDialog,QLabel,QLineEdit,QListView,QVBoxLayout


class ArchiveSearch(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle("定位学习天体")
        self.resize(530,450)
        self.result = None
        self.keys = []
        col = QVBoxLayout(self)
        self.query = QLineEdit()
        self.query.setPlaceholderText("搜索学科、主题、日期或日志")
        col.addWidget(self.query)
        self.listing = QListView()
        self.listing.setUniformItemSizes(True)
        self.model = QStringListModel(self)
        self.listing.setModel(self.model)
        col.addWidget(self.listing)
        self.count = QLabel()
        col.addWidget(self.count)
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.setInterval(140)
        self.delay.timeout.connect(self.refresh)
        self.query.textChanged.connect(lambda _:self.delay.start())
        self.query.returnPressed.connect(self.first)
        self.listing.activated.connect(self.choose)
        self.refresh()
        self.query.setFocus()

    def refresh(self):
        self.delay.stop()
        catalog = self.parent().catalog
        query = self.query.text().strip().casefold()
        labels, self.keys = [], []
        def add(label,key):
            labels.append(label)
            self.keys.append(key)
        for tag,g in catalog.galaxies.items():
            if query in g.name.casefold():
                add("星系　"+g.name,("scope",(tag,)))
        for tag,name in catalog.topics:
            subject = catalog.galaxies[tag].name
            if query in (subject+" "+name).casefold():
                add("星团　"+subject+"　/　"+name,("scope",(tag,name)))
        for star in catalog.stars.values():
            a = star.activity
            title = star.topic or catalog.galaxies[a.tag].name
            label = f"{a.day}　{catalog.galaxies[a.tag].name}　{title}　·　{a.ms/60000:.1f} 分钟"
            if query in label.casefold() or query in a.mode_name.casefold() or a.matches(query):
                add(label,("star",star.key))
        self.model.setStringList(labels)
        self.count.setText(f"{len(labels):,} 个结果" if labels else "没有匹配的学科、主题或学习活动")
        if labels:
            self.listing.setCurrentIndex(self.model.index(0,0))

    def first(self):
        if self.delay.isActive():
            self.refresh()
        self.choose(self.listing.currentIndex())

    def choose(self,index):
        if index.isValid() and index.row()<len(self.keys):
            self.result = self.keys[index.row()]
            self.accept()
