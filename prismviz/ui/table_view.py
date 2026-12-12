"""Vue agrégée : tableau triable, une ligne par cluster/host (option C).

Barres colorées CPU/RAM, tri numérique par colonne, double-clic sur une ligne
pour ouvrir le détail de l'entité (signal ``row_activated`` → nom de l'entité).
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal, QSortFilterProxyModel, QRect
from PySide6.QtGui import QColor, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QStyledItemDelegate,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from ..export import AggRow
from ..stats import format_pair

_COLS = ["Nom", "CPU %", "RAM %", "RAM (Go)", "Stockage %", "Stockage"]
_CPU_COL = 1
_RAM_COL = 2
_STORAGE_PCT_COL = 4
_SORT_ROLE = Qt.UserRole + 1
_DASH = "—"


def _color(pct: float) -> QColor:
    if pct >= 85:
        return QColor("#ef4444")
    if pct >= 70:
        return QColor("#f59e0b")
    return QColor("#10b981")


class _BarDelegate(QStyledItemDelegate):
    """Draws a proportional colored bar behind the percentage text."""

    def paint(self, painter, option, index):
        pct = index.data(_SORT_ROLE)
        if isinstance(pct, (int, float)) and pct >= 0:
            rect = option.rect
            w = int(rect.width() * min(100.0, pct) / 100.0)
            bar = QRect(rect.left(), rect.top() + 4, w, rect.height() - 8)
            painter.save()
            painter.fillRect(bar, _color(pct))
            painter.restore()
        super().paint(painter, option, index)


class TableView(QWidget):
    row_activated = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._model = QStandardItemModel(0, len(_COLS))
        self._model.setHorizontalHeaderLabels(_COLS)

        self._proxy = QSortFilterProxyModel()
        self._proxy.setSourceModel(self._model)
        self._proxy.setSortRole(_SORT_ROLE)

        self._table = QTableView()
        self._table.setModel(self._proxy)
        self._table.setSortingEnabled(True)
        self._table.setSelectionBehavior(QTableView.SelectRows)
        self._table.setEditTriggers(QTableView.NoEditTriggers)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.setItemDelegateForColumn(_CPU_COL, _BarDelegate(self._table))
        self._table.setItemDelegateForColumn(_RAM_COL, _BarDelegate(self._table))
        self._table.setItemDelegateForColumn(_STORAGE_PCT_COL, _BarDelegate(self._table))
        self._table.doubleClicked.connect(self._on_double_click)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._table)

    # ---- data ------------------------------------------------------------
    @staticmethod
    def _pct_item(value: float | None) -> QStandardItem:
        it = QStandardItem(_DASH if value is None else f"{round(value)} %")
        it.setData(-1.0 if value is None else float(value), _SORT_ROLE)
        return it

    @staticmethod
    def _go_item(used: float | None, total: float | None) -> QStandardItem:
        if used is None and total is None:
            text = _DASH
        elif total is None:
            text = f"{round(used)}"
        else:
            text = f"{round(used) if used is not None else _DASH} / {round(total)}"
        it = QStandardItem(text)
        it.setData(-1.0 if used is None else float(used), _SORT_ROLE)
        return it

    @staticmethod
    def _cap_item(used_bytes: float | None, total_bytes: float | None) -> QStandardItem:
        it = QStandardItem(format_pair(used_bytes, total_bytes))
        it.setData(-1.0 if used_bytes is None else float(used_bytes), _SORT_ROLE)
        return it

    def set_rows(self, rows: list[AggRow]) -> None:
        self._model.removeRows(0, self._model.rowCount())
        for r in rows:
            name = QStandardItem(r.name or _DASH)
            name.setData(r.name or "", _SORT_ROLE)
            self._model.appendRow(
                [
                    name,
                    self._pct_item(r.cpu_pct),
                    self._pct_item(r.ram_pct),
                    self._go_item(r.ram_go_used, r.ram_go_total),
                    self._pct_item(r.storage_pct),
                    self._cap_item(r.storage_used_bytes, r.storage_total_bytes),
                ]
            )

    def _on_double_click(self, proxy_index) -> None:
        name = self._proxy.index(proxy_index.row(), 0).data()
        if name:
            self.row_activated.emit(name)

    # ---- helpers / introspection ----------------------------------------
    def row_count(self) -> int:
        return self._proxy.rowCount()

    def sort_by_cpu_desc(self) -> None:
        self._proxy.sort(_CPU_COL, Qt.DescendingOrder)

    def first_row_name(self) -> str:
        return self._proxy.index(0, 0).data()
