"""Vue d'une entité : deux jauges (instantané) + une courbe historique.

Le widget central (``central_widget``) est exactement ce que l'export image
capture.
"""
from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..entities import Entity
from ..stats import (
    Series,
    UsageSeries,
    bytes_to_go,
    format_pair,
    format_cpu_topology,
    format_vcpu,
)
from .gauges import Gauge

_CPU_PEN = pg.mkPen("#3b82f6", width=2)
_RAM_PEN = pg.mkPen("#10b981", width=2)
_STORAGE_PEN = pg.mkPen("#f59e0b", width=2)


class EntityView(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        pg.setConfigOptions(antialias=True, background="#161922", foreground="#8b93a7")

        self._title = QLabel("")
        self._title.setStyleSheet("color:#e5e9f0; font-weight:600; font-size:15px;")

        # Titre au-dessus du rond ; la légende sous le rond change par entité.
        self.cpu_gauge = Gauge(title="CPU")
        self.ram_gauge = Gauge(title="Mémoire")
        self.storage_gauge = Gauge(title="Stockage")
        gauges = QHBoxLayout()
        gauges.addWidget(self.cpu_gauge)
        gauges.addWidget(self.ram_gauge)
        gauges.addWidget(self.storage_gauge)

        self.plot = pg.PlotWidget(axisItems={"bottom": pg.DateAxisItem()})
        self._legend = self.plot.addLegend()
        self.plot.showGrid(x=True, y=True, alpha=0.2)
        self.plot.setYRange(0, 100)
        self.plot.setLabel("left", "%")
        self._cpu_curve = self.plot.plot([], [], pen=_CPU_PEN, name="CPU %")
        self._ram_curve = self.plot.plot([], [], pen=_RAM_PEN, name="RAM %")
        self._storage_curve = self.plot.plot([], [], pen=_STORAGE_PEN, name="Stockage %")
        self._storage_in_legend = True

        layout = QVBoxLayout(self)
        layout.addWidget(self._title)
        layout.addLayout(gauges)
        layout.addWidget(self.plot, stretch=1)

    def central_widget(self) -> QWidget:
        return self

    def legend_labels(self) -> list[str]:
        """Libellés actuellement présents dans la légende du graphique."""
        labels = []
        for _, lbl in getattr(self._legend, "items", []):
            text = getattr(lbl, "text", None)
            if text is not None:
                labels.append(text)
        return labels

    def _set_storage_in_legend(self, present: bool) -> None:
        if present and not self._storage_in_legend:
            self._legend.addItem(self._storage_curve, "Stockage %")
            self._storage_in_legend = True
        elif not present and self._storage_in_legend:
            self._legend.removeItem(self._storage_curve)
            self._storage_in_legend = False

    @staticmethod
    def _xy(series: Series):
        xs = [t.timestamp() for t, _ in series.points]
        ys = [v for _, v in series.points]
        return xs, ys

    def show_usage(self, entity: Entity, usage: UsageSeries, window: str) -> None:
        self._title.setText(f"{entity.display or entity.name}  ·  fenêtre {window}")

        is_vm = entity.kind == "vm"

        # CPU : sous le rond, les vCPU pour une VM, sinon sockets / cœurs.
        if is_vm:
            cpu_caption = format_vcpu(entity.num_cpu_sockets, entity.num_cpu_cores)
        else:
            cpu_caption = format_cpu_topology(
                entity.num_cpu_sockets, entity.num_cpu_cores
            )
        self.cpu_gauge.set_value(usage.cpu_pct.last(), cpu_caption)

        ram_last = usage.ram_pct.last()
        caption = ""
        used_go = None
        if usage.ram_bytes_used and usage.ram_bytes_used.last() is not None:
            used_go = bytes_to_go(usage.ram_bytes_used.last())
        elif ram_last is not None and usage.ram_total_bytes:
            used_go = ram_last / 100.0 * bytes_to_go(usage.ram_total_bytes)
        if used_go is not None and usage.ram_total_bytes:
            caption = f"{round(used_go)} Go / {round(bytes_to_go(usage.ram_total_bytes))} Go"
        elif used_go is not None:
            caption = f"{round(used_go)} Go"
        self.ram_gauge.set_value(ram_last, caption)

        # Stockage : masqué pour les VMs (pas de métrique de stockage).
        self.storage_gauge.setVisible(not is_vm)
        self._set_storage_in_legend(not is_vm)
        st_used = None
        if usage.storage_bytes_used and usage.storage_bytes_used.points:
            st_used = usage.storage_bytes_used.last()
        st_caption = "Stockage"
        if st_used is not None or usage.storage_total_bytes:
            st_caption = format_pair(st_used, usage.storage_total_bytes)
        self.storage_gauge.set_value(usage.storage_pct.last(), st_caption)

        cx, cy = self._xy(usage.cpu_pct)
        rx, ry = self._xy(usage.ram_pct)
        sx, sy = self._xy(usage.storage_pct)
        self._cpu_curve.setData(cx, cy)
        self._ram_curve.setData(rx, ry)
        self._storage_curve.setData([] if is_vm else sx, [] if is_vm else sy)
