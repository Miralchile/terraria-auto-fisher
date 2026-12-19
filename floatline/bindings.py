"""Terraria's active gameplay bindings in input profiles.json."""

import json
import os
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

FISH_KEYS = ("K", "L", "P", "O")
FILENAME = "input profiles.json"


class Bindings:
    def __init__(self, path: Path):
        if path.name != FILENAME:
            raise ValueError(f"请选择原版游戏的 {FILENAME}。")
        self.path = path
        self.original = path.read_bytes()
        self.data = json.loads(self.original.decode("utf-8-sig"))
        try:
            self.name = self.data["Selected Profile"]
            self.actions = self.data[self.name]["Mouse And Keyboard"]
            self.use = self.actions["MouseLeft"]
        except (KeyError, TypeError) as exc:
            raise ValueError(f"无法读取当前方案的「使用物品」键位（{exc}）。") from exc
        if not self.use or not all(
            isinstance(keys, list) and all(isinstance(key, str) for key in keys)
            for keys in self.actions.values()
        ):
            raise ValueError("键位列表格式错误，请在游戏中重新保存控制设置。")

    def conflict(self, key: str) -> str | None:
        for action, keys in self.actions.items():
            if action != "MouseLeft" and key in keys:
                return action
        return None

    @property
    def bound(self) -> str | None:
        return next((k for k in FISH_KEYS if k in self.use), None)

    def fishing_key(self) -> str:
        key = self.bound
        if not key:
            raise ValueError("「使用物品」还没有钓鱼键。请退出游戏，打开「设置钓鱼键」。")
        if action := self.conflict(key):
            raise ValueError(f"{key} 还绑定了 {action}，请在游戏控制设置里解除冲突。")
        return key

    def add(self, key: str) -> Path:
        if key not in FISH_KEYS or self.bound or self.conflict(key):
            raise ValueError(f"无法添加 {key}，请检查已有绑定和冲突。")
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup = self.path.with_name(f"{FILENAME}.floatline-{stamp}.bak")
        with backup.open("xb") as f:
            f.write(self.original)
        self.use.append(key)
        self._save()
        return backup

    def undo(self, key: str, backup: Path):
        # The game may have saved other options since then. Only undo our key.
        old = json.loads(backup.read_bytes().decode("utf-8-sig"))
        prior = old[self.name]["Mouse And Keyboard"]["MouseLeft"]
        if old["Selected Profile"] != self.name or self.use != [*prior, key] or not prior:
            raise ValueError("「使用物品」的键位已改变，请在游戏内手动调整。")
        self.use.remove(key)
        self._save()

    def _save(self):
        payload = json.dumps(self.data, ensure_ascii=False, indent=2).encode("utf-8")
        with NamedTemporaryFile(dir=self.path.parent, delete_on_close=False) as temp:
            temp.write(payload)
            temp.close()
            if self.path.read_bytes() != self.original:
                raise RuntimeError("键位文件已被其他程序修改。请关闭游戏后重新打开设置。")
            os.replace(temp.name, self.path)
