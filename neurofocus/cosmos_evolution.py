"""Date controls share the archive's calendar-day cutoff and active filters."""
from datetime import timedelta
from PySide6.QtCore import Qt,QSignalBlocker,QTimer
from PySide6.QtWidgets import QWidget,QHBoxLayout,QComboBox,QSlider,QPushButton


class Evolution(QWidget):
    def __init__(self,archive):
        super().__init__()
        self.archive = archive
        row = QHBoxLayout(self)
        row.setContentsMargins(14,2,14,5)
        self.play = QPushButton("播放")
        self.play.clicked.connect(self.toggle)
        row.addWidget(self.play)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setAccessibleName("显示截至所选日期的学习活动")
        self.slider.setTracking(False)
        self.slider.valueChanged.connect(archive.slide.setValue)
        row.addWidget(self.slider,1)
        self.day = archive.date_edit(archive.min_day)
        self.day.setAccessibleName("宇宙演化日期")
        self.day.dateChanged.connect(lambda d:archive.slide.setValue((d.toPython()-archive.min_day).days))
        row.addWidget(self.day)
        self.speed = QComboBox()
        self.speed.setAccessibleName("演化速度")
        for step in (1,7,30):
            self.speed.addItem(f"{step} 天 / 步",step)
        row.addWidget(self.speed)
        latest = QPushButton("最新")
        latest.clicked.connect(self.latest)
        row.addWidget(latest)
        self.timer = QTimer(self)
        self.timer.setInterval(320)
        self.timer.timeout.connect(self.step)
        self.sync()

    def sync(self):
        a = self.archive
        with QSignalBlocker(self.slider),QSignalBlocker(self.day):
            self.slider.setRange(0,a.slide.maximum())
            self.slider.setValue(a.slide.value())
            self.day.setDateRange(a.min_day,a.max_day)
            self.day.setDate(a.min_day+timedelta(days=a.slide.value()))
        self.play.setEnabled(a.slide.maximum()>0)
        if a.slide.value()==a.slide.maximum():
            self.stop()

    def toggle(self):
        if self.timer.isActive():
            self.stop()
            return
        self.archive.ticker.stop()
        self.archive.play.setText("播放演化")
        slider = self.archive.slide
        if slider.value()==slider.maximum():
            slider.setValue(0)
        self.timer.start()
        self.play.setText("暂停")

    def step(self):
        slider = self.archive.slide
        slider.setValue(min(slider.maximum(),slider.value()+self.speed.currentData()))
        if slider.value()==slider.maximum():
            self.stop()

    def stop(self):
        self.timer.stop()
        self.play.setText("播放")

    def latest(self):
        self.stop()
        self.archive.slide.setValue(self.archive.slide.maximum())

    def hideEvent(self,event):
        self.stop()
        super().hideEvent(event)
