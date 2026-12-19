"""Opt-in setup of a secondary key in the active Terraria gameplay profile."""

import json
import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtWidgets import QComboBox, QDialog, QFileDialog, QHBoxLayout, QVBoxLayout

from .bindings import FILENAME, FISH_KEYS, Bindings
from .picker import button, label


def profile_path(settings) -> Path:
    if settings.contains("profile"):
        return Path(settings.value("profile"))
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Terraria" / FILENAME
    docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
    return Path(docs) / "My Games" / "Terraria" / FILENAME


class KeyDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.settings = parent.settings
        self.desktop = parent.desktop
        self.setWindowTitle("设置钓鱼键")
        self.setObjectName("keyDialog")
        self.setFixedWidth(470)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 22)
        layout.setSpacing(14)
        layout.addWidget(label("设置钓鱼键", "title"))
        description = label(
            "先完全退出游戏。给「使用物品」加一个键，保留原来的左键和菜单操作。", "body"
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        row = QHBoxLayout()
        row.addWidget(label("游戏键位文件", "counter"))
        row.addStretch()
        choose = button("选择文件…")
        choose.clicked.connect(self.browse)
        row.addWidget(choose)
        layout.addLayout(row)
        self.path_label = label("", "small")
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.path_label.setWordWrap(True)
        self.path_label.setMinimumWidth(410)
        layout.addWidget(self.path_label)
        row = QHBoxLayout()
        self.binding = label("", "body")
        row.addWidget(self.binding)
        row.addStretch()
        self.combo = QComboBox()
        self.combo.addItems(FISH_KEYS)
        self.combo.setAccessibleName("钓鱼键")
        self.combo.currentIndexChanged.connect(self.update_action)
        row.addWidget(self.combo)
        layout.addLayout(row)
        self.hint = label("", "small")
        self.hint.setMinimumHeight(45)
        self.hint.setWordWrap(True)
        self.hint.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.hint)
        row = QHBoxLayout()
        self.submit = button("", "submit")
        self.submit.clicked.connect(self.apply)
        done = button("关闭")
        done.clicked.connect(self.accept)
        row.addStretch()
        row.addWidget(self.submit)
        row.addWidget(done)
        layout.addLayout(row)
        self.load(profile_path(self.settings))

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择原版游戏的键位文件", "", "JSON (*.json)")
        if path:
            self.load(Path(path))

    def load(self, path):
        self.path_label.setText(str(path))
        try:
            self.profile = Bindings(path)
        except (OSError, ValueError) as exc:
            self.profile = None
            self.binding.setText("未读取到键位")
            self.combo.setEnabled(False)
            self.submit.hide()
            if isinstance(exc, FileNotFoundError):
                self.hint.setText(
                    "未找到文件。先进入一次游戏再退出，或选择实际的 input profiles.json。"
                )
            else:
                self.hint.setText(str(exc))
            return
        self.settings.setValue("profile", str(path))
        profile = self.profile
        self.binding.setText(f"{profile.name}  ·  使用物品   {' + '.join(profile.use)}")
        self.combo.setEnabled(not profile.bound)
        if profile.bound:
            self.combo.setCurrentText(profile.bound)
        self.update_action()

    def update_action(self):
        key = self.combo.currentText()
        profile = self.profile
        self.submit.show()
        self.submit.setEnabled(True)
        if profile.bound:
            record = json.loads(self.settings.value("lastEdit", "[]"))
            if record[:3] == [str(profile.path), profile.name, key]:
                self.backup = profile.path.with_name(record[3])
                self.submit.setText(f"撤销添加 {key}")
            else:
                self.submit.hide()
            if conflict := profile.conflict(key):
                self.hint.setText(f"{key} 同时绑定了 {conflict}，请先解除冲突。")
            else:
                self.hint.setText(f"已绑定。进游戏选好鱼竿，手按 {key} 可测试抛竿和收竿。")
        else:
            self.submit.setText(f"备份并添加 {key}")
            if conflict := profile.conflict(key):
                self.hint.setText(f"{key} 已绑定 {conflict}，请换一个键。")
                self.submit.setEnabled(False)
            else:
                self.hint.setText(
                    "原文件备份保存在同一目录。以后可在这里撤销，只移除这次添加的按键。"
                )

    def apply(self):
        profile = self.profile
        key = self.combo.currentText()
        try:
            if self.desktop.running():
                raise RuntimeError("游戏仍在运行。请完全退出泰拉瑞亚后再修改键位。")
            if profile.bound:
                profile.undo(key, self.backup)
                self.settings.remove("lastEdit")
                message = f"已移除 {key}，保留其他键位。"
            else:
                backup = profile.add(key)
                record = [str(profile.path), profile.name, key, backup.name]
                self.settings.setValue("lastEdit", json.dumps(record))
                message = f"已添加 {key}，请重新打开游戏。备份文件为 {backup.name}"
            self.load(profile.path)
            self.hint.setText(message)
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            self.load(profile.path)
            self.hint.setText(str(exc))
