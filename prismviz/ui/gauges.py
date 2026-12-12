"""Jauge circulaire pour l'état instantané CPU / RAM.

Un arc rempli proportionnel au pourcentage, coloré par seuil
(vert < 70, ambre < 85, rouge >= 85). ``None`` affiche « — ».
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

_COLORS = {
    "ok": QColor("#10b981"),
    "warn": QColor("#f59e0b"),
    "crit": QColor("#ef4444"),
    "none": QColor("#6b7280"),
}
_TRACK = QColor("#262b38")
_DASH = "—"


class Gauge(QWidget):
    def __init__(
        self,
        title: str = "",
        caption: str = "",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._value: float | None = None
        self._title = title
        self._caption = caption
        self.setMinimumSize(140, 182)

    # ---- state -----------------------------------------------------------
    def set_value(self, pct: float | None, caption: str | None = None) -> None:
        self._value = pct
        if caption is not None:
            self._caption = caption
        self.update()

    def set_title(self, title: str) -> None:
        self._title = title
        self.update()

    def value_text(self) -> str:
        if self._value is None:
            return _DASH
        return f"{round(self._value)}%"

    def title_text(self) -> str:
        return self._title

    def caption_text(self) -> str:
        return self._caption

    def zone(self) -> str:
        if self._value is None:
            return "none"
        if self._value >= 85:
            return "crit"
        if self._value >= 70:
            return "warn"
        return "ok"

    # ---- painting --------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        top_band = 22 if self._title else 0  # titre au-dessus
        bot_band = 22                          # légende en-dessous
        avail = self.height() - top_band - bot_band
        side = min(self.width(), avail)
        margin = 14
        rect = QRectF(
            (self.width() - side) / 2 + margin,
            top_band + (avail - side) / 2 + margin,
            side - 2 * margin,
            side - 2 * margin,
        )

        # Titre au-dessus du rond.
        if self._title:
            p.setPen(QColor("#c9d1e0"))
            tf = QFont()
            tf.setPointSize(10)
            tf.setBold(True)
            p.setFont(tf)
            title_rect = QRectF(0, 2, self.width(), 18)
            p.drawText(title_rect, Qt.AlignCenter, self._title)

        pen = QPen(_TRACK, 14, Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, 0, 360 * 16)

        if self._value is not None:
            span = int(max(0.0, min(100.0, self._value)) / 100.0 * 360)
            pen.setColor(_COLORS[self.zone()])
            p.setPen(pen)
            p.drawArc(rect, 90 * 16, -span * 16)

        p.setPen(QColor("#e5e9f0"))
        f = QFont()
        f.setPointSize(20)
        f.setBold(True)
        p.setFont(f)
        p.drawText(rect, Qt.AlignCenter, self.value_text())

        if self._caption:
            p.setPen(QColor("#8b93a7"))
            cf = QFont()
            cf.setPointSize(9)
            p.setFont(cf)
            cap_rect = QRectF(0, self.height() - 22, self.width(), 18)
            p.drawText(cap_rect, Qt.AlignCenter, self._caption)
        p.end()
