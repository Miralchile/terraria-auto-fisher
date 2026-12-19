import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from .catalog import DEFAULT_IDS
from .picker import Picker, button, label
from .session import Session
from .sonar import Sonar

HERE = Path(__file__).parent
ART = HERE / "art"


class MainWindow(QWidget):
    def __init__(self, desktop, settings: QSettings):
        super().__init__()
        self.desktop = desktop
        self.settings = settings
        self.mark = self.session = self.reader = None
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.keys = set()
        self.last_preview = 0.0
        self.setWindowTitle("浮标 · Terraria Auto Fisher")
        self.setWindowIcon(QIcon(str(ART / "icon.svg")))
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground)
        style = (HERE / "desktop.qss").read_text(encoding="utf-8")
        self.setStyleSheet(style.replace("@art", ART.as_posix()))
        self.setMinimumSize(856, 590)
        self.resize(910, 640)
        layout = QHBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(283)
        layout.addWidget(side)
        panel = QVBoxLayout(side)
        panel.setContentsMargins(22, 23, 22, 21)
        panel.setSpacing(10)
        brand = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(44, 44))
        brand.addWidget(logo)
        brand.addWidget(label("浮标", "brand"))
        brand.addWidget(label("  Floatline", "english"))
        brand.addStretch()
        panel.addLayout(brand)
        panel.addSpacing(8)
        self.preview = QLabel()
        self.preview.setFixedSize(239, 106)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setPixmap(
            QPixmap(str(ART / "pond.svg")).scaled(
                self.preview.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation
            )
        )
        panel.addWidget(self.preview)

        session_info = QHBoxLayout()
        self.state = label("待标记", "stat")
        self.counter = label("收竿 0 次", "tag")
        session_info.addWidget(self.state)
        session_info.addStretch()
        session_info.addWidget(self.counter)
        panel.addLayout(session_info)
        self.detail = label("先在游戏中手动抛出第一竿。", "minor")
        self.detail.setWordWrap(True)
        self.detail.setMinimumHeight(38)
        panel.addWidget(self.detail)
        self.permission = button("申请权限", "help")
        self.permission.hide()
        self.permission.clicked.connect(lambda: self.permissions(True))
        panel.addWidget(self.permission)
        self.modes = QButtonGroup(self)
        self.everything = button("无声呐     咬钩就收竿", "mode")
        self.sonar = button("有声呐     只收白名单", "mode")
        for mode in (self.everything, self.sonar):
            mode.setCheckable(True)
            self.modes.addButton(mode)
            panel.addWidget(mode)
        use_sonar = self.settings.value("sonar", False, type=bool)
        (self.sonar if use_sonar else self.everything).setChecked(True)
        self.modes.buttonClicked.connect(self.configure)
        panel.addStretch()
        for key, text in [
            ("[", "鼠标指向浮漂，标记位置"),
            ("]", "移回瞄准点，开始或停止"),
            ("Esc", "立即停止"),
        ]:
            row = QHBoxLayout()
            keycap = label(key, "key")
            keycap.setFixedWidth(43)
            keycap.setAlignment(Qt.AlignCenter)
            row.addWidget(keycap)
            row.addWidget(label(text, "step"))
            row.addStretch()
            panel.addLayout(row)
        self.stop_button = button("停止钓鱼", "stop")
        self.stop_button.clicked.connect(lambda: self.stop("已手动停止。"))
        self.stop_button.hide()
        panel.addWidget(self.stop_button)

        selected = json.loads(settings.value("selected", json.dumps(sorted(DEFAULT_IDS))))
        self.picker = Picker(selected)
        self.picker.changed.connect(self.configure)
        layout.addWidget(self.picker, 1)
        self.update_mode()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(50)
        if sys.platform == "darwin":
            self.permissions(False)

    def permissions(self, request):
        if request:
            self.desktop.request_permission()
        missing = self.desktop.missing_permissions()
        self.permission.setVisible(bool(missing))
        if missing:
            self.state.setText("需要系统权限")
            self.detail.setText("在隐私与安全性中允许" + "、".join(missing) + "，然后重启应用。")
            self.permission.setText(f"申请{missing[0]}权限")
        else:
            self.state.setText("待标记")
            self.detail.setText("先在游戏中手动抛出第一竿。")

    def update_mode(self):
        if self.sonar.isChecked():
            self.picker.foot.setText("声呐药效消失或未读清名称时，保持鱼线入水，等待下一次提示。")
            if self.reader is None:
                self.reader = self.executor.submit(Sonar)
        else:
            self.picker.foot.setText("当前为无声呐模式，白名单仅在有声呐模式下生效。")

    def configure(self):
        self.settings.setValue("sonar", self.sonar.isChecked())
        self.settings.setValue("selected", json.dumps(sorted(self.picker.selected)))
        self.update_mode()

    def stop(self, reason):
        if self.session:
            self.session.close()
            self.session = None
        self.state.setText("已停止")
        self.detail.setText(reason)
        self.stop_button.hide()
        self.everything.setEnabled(True)
        self.sonar.setEnabled(True)
        self.picker.setEnabled(True)

    def start(self):
        if self.mark is None:
            raise ValueError("请先抛竿，把鼠标指向浮漂，按左方括号键标记。")
        window, point = self.mark
        sonar = self.sonar.isChecked()
        self.session = Session(
            self.desktop,
            window,
            point,
            frozenset(self.picker.selected) if sonar else None,
            self.reader if sonar else None,
            self.executor,
        )
        self.state.setText("钓鱼中")
        self.counter.setText("收竿 0 次")
        self.stop_button.show()
        self.everything.setEnabled(False)
        self.sonar.setEnabled(False)
        self.picker.setEnabled(False)
        QApplication.beep()

    def tick(self):
        if self.permission.isVisible():
            return
        try:
            keys = self.desktop.pressed()
            new = keys - self.keys
            self.keys = keys
            if self.session and new:
                self.stop("已手动停止。")
                return
            if "[" in new:
                window = self.desktop.check_window()
                point = self.desktop.position()
                window.region(point)
                self.mark = window, point
                self.state.setText("已标记")
                self.detail.setText("将鼠标移回刚才的抛竿瞄准点，按 ] 开始。")
                QApplication.beep()
            elif "]" in new:
                self.start()
            if self.session:
                frame = self.session.tick()
                self.detail.setText(self.session.status)
                self.counter.setText(f"收竿 {self.session.reels} 次")
                if time.monotonic() - self.last_preview >= 0.25:
                    self.show_frame(frame)
                    self.last_preview = time.monotonic()
        except Exception as exc:  # noqa: BLE001 - a failed desktop operation must end the session.
            self.stop(str(exc) or type(exc).__name__)
            QApplication.beep()

    def show_frame(self, frame):
        x, y = self.session.fishing.point
        image = frame.copy()
        cv2.circle(image, (x, y), 18, (98, 225, 255), 2)
        h, w = image.shape[:2]
        qimage = QImage(image.data, w, h, image.strides[0], QImage.Format_BGR888)
        self.preview.setPixmap(
            QPixmap.fromImage(qimage).scaled(
                self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
        )
        self.last_preview = time.monotonic()

    def closeEvent(self, event):
        self.timer.stop()
        self.stop("已关闭。")
        self.executor.shutdown(wait=False, cancel_futures=True)
        event.accept()
