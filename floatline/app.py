import json
import sys
import time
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

from .bindings import Bindings
from .catalog import DEFAULT_IDS
from .picker import Picker, button, label
from .session import Session
from .setup import KeyDialog, profile_path
from .sonar import warm_up, worker_pool

HERE = Path(__file__).parent
ART = HERE / "art"


class MainWindow(QWidget):
    def __init__(self, desktop, settings: QSettings):
        super().__init__()
        self.desktop = desktop
        self.settings = settings
        self.mark = self.session = self.reader = None
        self.executor = worker_pool()
        self.warming_up = False
        self.keys = set()
        self.last_preview = 0.0
        self.setWindowTitle("浮标 · Floatline 0.3.0")
        self.setWindowIcon(QIcon(str(ART / "icon.svg")))
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground)
        style = (HERE / "desktop.qss").read_text(encoding="utf-8")
        self.setStyleSheet(style.replace("@art", ART.as_posix()))
        self.setMinimumSize(856, 620)
        self.resize(930, 660)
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
        self.state = label("", "stat")
        self.counter = label("收竿 0 次", "tag")
        session_info.addWidget(self.state)
        session_info.addStretch()
        session_info.addWidget(self.counter)
        panel.addLayout(session_info)
        self.detail = label("", "minor")
        self.detail.setWordWrap(True)
        self.detail.setMinimumHeight(38)
        panel.addWidget(self.detail)
        self.permission = button("申请权限", "help")
        self.permission.hide()
        self.permission.clicked.connect(lambda: self.permissions(True))
        panel.addWidget(self.permission)
        self.setup = button("设置钓鱼键", "setup")
        self.setup.clicked.connect(self.edit_key)
        panel.addWidget(self.setup)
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
            ("]", "瞄准水面，抛出第一竿"),
            ("[", "指向浮漂，标记后自动钓"),
            ("]  /  Esc", "停止钓鱼"),
        ]:
            row = QHBoxLayout()
            keycap = label(key, "key")
            keycap.setFixedWidth(58)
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
        self.timer.start(16)
        self.refresh()

    def refresh(self):
        self.setup.setText("设置钓鱼键")
        self.state.setText("请设置钓鱼键")
        try:
            key = Bindings(profile_path(self.settings)).fishing_key()
            self.setup.setText(f"钓鱼键  {key}    ·    键位设置")
            self.state.setText("准备就绪")
            self.detail.setText("手持鱼竿，瞄准水面后按 ]。")
        except FileNotFoundError:
            self.detail.setText("未找到游戏键位文件。点击下方设置，选择 input profiles.json。")
        except (OSError, ValueError) as exc:
            self.detail.setText(str(exc))
        if sys.platform == "darwin":
            self.permissions(False)

    def edit_key(self):
        self.timer.stop()
        self.mark = None
        try:
            KeyDialog(self).exec()
            self.refresh()
        finally:
            self.timer.start()

    def permissions(self, request):
        if request:
            self.desktop.request_permission()
        missing = self.desktop.missing_permissions()
        self.permission.setVisible(bool(missing))
        if missing:
            self.state.setText("需要系统权限")
            self.detail.setText("在隐私与安全性中允许" + "、".join(missing) + "，然后重启应用。")
            self.permission.setText(f"申请{missing[0]}权限")
        elif request:
            self.refresh()

    def update_mode(self):
        if not self.sonar.isChecked():
            self.picker.foot.setText("当前为无声呐模式，白名单仅在有声呐模式下生效。")
            return
        if self.reader is None:
            self.reader = self.executor.submit(warm_up)
        self.warming_up = not self.reader.done()
        if self.warming_up:
            self.picker.foot.setText("正在加载本地声呐识别…  可以继续编辑白名单。")
        elif error := self.reader.exception():
            self.picker.foot.setText(f"声呐启动失败 · {error}")
        else:
            self.picker.foot.setText("声呐已就绪 · 药效消失或未读清名称时不会收竿。")

    def configure(self):
        self.settings.setValue("sonar", self.sonar.isChecked())
        self.settings.setValue("selected", json.dumps(sorted(self.picker.selected)))
        self.update_mode()

    def stop(self, reason):
        active, self.session = self.session, None
        self.mark = None
        self.state.setText("已停止" if active else "未启动")
        self.detail.setText(reason)
        self.stop_button.hide()
        for widget in (self.everything, self.sonar, self.picker, self.setup):
            widget.setEnabled(True)
        if active:
            try:
                active.close()
            except (OSError, RuntimeError) as exc:
                self.detail.setText(f"{reason} 释放输入时出错：{exc}")

    def start(self):
        window, point = self.mark if self.mark else (self.desktop.check_window(), None)
        sonar = self.sonar.isChecked()
        if sonar:
            self.update_mode()
            if self.reader.done():
                self.reader.result()
        try:
            key = Bindings(profile_path(self.settings)).fishing_key()
        except FileNotFoundError as exc:
            raise ValueError("找不到键位文件，请先点击「设置钓鱼键」。") from exc
        self.session = Session(
            self.desktop,
            window,
            point,
            frozenset(self.picker.selected) if sonar else None,
            self.reader if sonar else None,
            self.executor,
            key,
        )
        self.mark = None
        self.counter.setText("收竿 0 次")
        self.stop_button.show()
        for widget in (self.everything, self.sonar, self.picker, self.setup):
            widget.setEnabled(False)
        QApplication.beep()

    def tick(self):
        if self.warming_up and self.reader.done():
            self.warming_up = False
            self.update_mode()
        if self.permission.isVisible():
            return
        try:
            keys = self.desktop.pressed()
            new = keys - self.keys
            self.keys = keys
            if self.session:
                if new & {"]", "Esc"}:
                    self.stop("已手动停止。")
                    return
                if "[" in new and self.session.first_cast is not None and not self.session.fishing:
                    self.session.mark(self.desktop.position())
                    QApplication.beep()
            elif "Esc" in new and self.mark:
                self.stop("已取消标记。")
            elif "[" in new:
                window = self.desktop.check_window()
                point = self.desktop.position()
                window.region(point)
                self.mark = window, point
                self.state.setText("已标记")
                self.detail.setText("鱼线留在水里。按 ] 接管，当前位置将用于下一次抛竿。")
                QApplication.beep()
            elif "]" in new and "Esc" not in keys:
                self.start()
            if self.session:
                frame = self.session.tick()
                if self.session.fishing:
                    self.state.setText("钓鱼中")
                elif self.session.first_cast is not None:
                    self.state.setText("等你标记")
                else:
                    self.state.setText("准备抛竿")
                self.detail.setText(self.session.status)
                if self.session.sonar_note:
                    self.picker.foot.setText(self.session.sonar_note)
                self.counter.setText(f"收竿 {self.session.reels} 次")
                if frame is not None and time.monotonic() - self.last_preview >= 0.25:
                    self.show_frame(frame)
        except Exception as exc:  # noqa: BLE001 - A failed desktop operation must end the session.
            self.stop(str(exc) or type(exc).__name__)
            QApplication.beep()

    def show_frame(self, frame):
        x, y = self.session.fishing.point
        # Keep the preview centered on the tracked bobber as it drifts.
        left = max(0, min(x - 240, frame.shape[1] - 480))
        top = max(0, y - 146)
        image = frame[top : top + 196, left : left + 480].copy()
        cv2.circle(image, (x - left, y - top), 18, (98, 225, 255), 2)
        if self.session.label_box:
            x1, y1, x2, y2 = self.session.label_box
            cv2.rectangle(image, (x1 - left, y1 - top), (x2 - left, y2 - top), (171, 248, 130), 2)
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
