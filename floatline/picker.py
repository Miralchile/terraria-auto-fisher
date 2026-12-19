from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .catalog import CATCHES, GROUPS, normalize


def label(text, name):
    widget = QLabel(text)
    widget.setObjectName(name)
    widget.setTextFormat(Qt.PlainText)
    return widget


def button(text, name=""):
    widget = QPushButton(text)
    widget.setObjectName(name)
    widget.setCursor(Qt.PointingHandCursor)
    return widget


class Picker(QWidget):
    changed = Signal()

    def __init__(self, ids):
        super().__init__()
        self.selected = set(ids)
        self.group = next(iter(GROUPS))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(29, 25, 25, 20)
        layout.setSpacing(16)
        header = QHBoxLayout()
        header.addWidget(label("声呐白名单", "title"))
        self.counter = label("", "counter")
        header.addWidget(self.counter)
        header.addStretch()
        clear = button("全部清空")
        clear.clicked.connect(lambda: self.update_selection(CATCHES, False))
        header.addWidget(clear)
        layout.addLayout(header)

        tabs = QHBoxLayout()
        tabs.setSpacing(0)
        self.tabs = QButtonGroup(self)
        self.buttons = {}
        for group in GROUPS:
            tab = button("", "tab")
            tab.setCheckable(True)
            tab.setChecked(group == self.group)
            tab.clicked.connect(lambda checked, g=group: self.choose(g))
            self.buttons[group] = tab
            self.tabs.addButton(tab)
            tabs.addWidget(tab, 1)
        layout.addLayout(tabs)

        controls = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索全部渔获 · 中文或英文")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.render)
        controls.addWidget(self.search, 1)
        self.select = button("全选本类")
        self.clear = button("清空本类")
        self.select.clicked.connect(lambda: self.update_selection(self.visible, True))
        self.clear.clicked.connect(lambda: self.update_selection(self.visible, False))
        controls.addWidget(self.select)
        controls.addWidget(self.clear)
        layout.addLayout(controls)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        layout.addWidget(self.scroll, 1)
        self.foot = label("", "small")
        layout.addWidget(self.foot)
        self.render()

    def choose(self, group):
        self.group = group
        if self.search.text():
            self.search.clear()
        else:
            self.render()

    def update_selection(self, items, select):
        ids = {item.id for item in items}
        if select:
            self.selected.update(ids)
        else:
            self.selected.difference_update(ids)
        self.refresh()
        self.changed.emit()

    def refresh(self):
        self.counter.setText(f"   已选 {len(self.selected)} / {len(CATCHES)}")
        for group, items in GROUPS.items():
            count = sum(c.id in self.selected for c in items)
            self.buttons[group].setText(f"{group}  {count}/{len(items)}")
        for item, check in self.checks.items():
            check.setChecked(item.id in self.selected)
        self.select.setEnabled(any(c.id not in self.selected for c in self.visible))
        self.clear.setEnabled(any(c.id in self.selected for c in self.visible))

    def render(self):
        query = normalize(self.search.text())
        self.visible = (
            [c for c in CATCHES if query in normalize(c.zh) or query in normalize(c.en)]
            if query
            else GROUPS[self.group]
        )
        self.select.setText("全选结果" if query else "全选本类")
        self.clear.setText("清空结果" if query else "清空本类")
        self.tabs.setExclusive(False)
        for group, tab in self.buttons.items():
            tab.setChecked(not query and group == self.group)
        self.tabs.setExclusive(True)
        view = QWidget()
        grid = QGridLayout(view)
        grid.setAlignment(Qt.AlignTop)
        grid.setContentsMargins(0, 0, 4, 0)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self.checks = {}
        for i, item in enumerate(self.visible):
            check = QCheckBox(item.zh)
            check.setToolTip(f"{item.en} · {item.group} · ID {item.id}")
            check.setCursor(Qt.PointingHandCursor)
            check.clicked.connect(lambda on, c=item: self.update_selection([c], on))
            self.checks[item] = check
            grid.addWidget(check, i // 2, i % 2)
        if not self.visible:
            grid.addWidget(label("没有匹配的渔获", "small"), 0, 0, 1, 2)
        self.scroll.setWidget(view)
        self.scroll.verticalScrollBar().setValue(0)
        self.refresh()
