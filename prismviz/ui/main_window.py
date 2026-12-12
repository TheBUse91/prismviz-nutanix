"""Fenêtre principale : sélection du périmètre, routage des vues, export.

Les appels réseau passent par le ``Worker`` (QThread) : l'interface ne gèle
jamais. Un minuteur rafraîchit l'instantané.
"""
from __future__ import annotations

import datetime as _dt

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCompleter,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QWidget,
    QVBoxLayout,
)

from ..entities import Entity, aggregate_cluster_cpu
from ..export import (
    export_aggregate_xlsx,
    export_entity_xlsx,
    export_filename,
    export_widget_png,
)
from ..stats import WINDOWS, fetch_entity_usage
from ..worker import Worker, fetch_aggregate
from .entity_view import EntityView
from .table_view import TableView

PERIMETERS = ["Un cluster", "Tous les clusters", "Un host", "Tous les hosts", "Une VM"]
_AGG_KIND = {"Tous les clusters": "cluster", "Tous les hosts": "host"}
_SINGLE_SOURCE = {"Un cluster": "cluster", "Un host": "host", "Une VM": "vm"}
REFRESH_MS = 30_000


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PrismViz — consommation CPU / RAM")
        self.resize(1000, 680)

        self._client = None
        self._worker = Worker(self)
        self._worker.done.connect(self._on_data)
        self._worker.failed.connect(self._on_error)

        self._clusters: list[Entity] = []
        self._hosts: list[Entity] = []
        self._vms: list[Entity] = []
        self._window = "24h"
        self._perimeter = "Un host"
        self._pending = None  # ("agg", None) | ("entity", Entity)
        self._last_entity: Entity | None = None
        self._last_usage = None
        self._last_rows: list = []

        self._build_ui()
        self._timer = QTimer(self)
        self._timer.setInterval(REFRESH_MS)
        self._timer.timeout.connect(self._reload)

    # ---- UI construction -------------------------------------------------
    def _build_ui(self) -> None:
        self.perimeter_combo = QComboBox()
        self.perimeter_combo.addItems(PERIMETERS)
        self.perimeter_combo.setCurrentText(self._perimeter)
        self.perimeter_combo.currentTextChanged.connect(self.set_perimeter)

        self.cluster_combo = QComboBox()
        self.host_combo = QComboBox()
        self.vm_combo = QComboBox()
        # Filtre « cluster » du périmètre « Un host » (restreint la liste d'hôtes).
        self.host_cluster_combo = QComboBox()

        for combo in (self.cluster_combo, self.host_combo, self.vm_combo):
            combo.currentIndexChanged.connect(self._reload)
        self.host_cluster_combo.currentIndexChanged.connect(
            self._on_host_cluster_filter_changed
        )

        # Sélecteurs éditables : on peut saisir un nom (ou un code) et
        # l'autocomplétion filtre la liste.
        self._make_searchable(self.cluster_combo, "Choisir ou saisir un cluster…")
        self._make_searchable(self.host_combo, "Choisir ou saisir un host…")
        self._make_searchable(self.vm_combo, "Choisir ou saisir une VM…")
        self._make_searchable(self.host_cluster_combo, "Filtrer par cluster…")

        top = QHBoxLayout()
        top.addWidget(QLabel("Périmètre :"))
        top.addWidget(self.perimeter_combo)
        top.addWidget(self.cluster_combo)
        top.addWidget(self.host_cluster_combo)
        top.addWidget(self.host_combo)
        top.addWidget(self.vm_combo)
        top.addStretch(1)

        # Bouton Démarrer/Arrêter l'actualisation automatique.
        self.auto_btn = QPushButton()
        self.auto_btn.setCheckable(True)
        self.auto_btn.setChecked(True)  # auto activé par défaut
        self.auto_btn.toggled.connect(self._toggle_auto)
        top.addWidget(self.auto_btn)
        self._update_auto_btn_text()

        self.btn_img = QPushButton("⬇ Export Image")
        self.btn_img.clicked.connect(self._export_image)
        self.btn_xls = QPushButton("⬇ Export Excel")
        self.btn_xls.clicked.connect(self._export_excel)
        top.addWidget(self.btn_img)
        top.addWidget(self.btn_xls)

        # Rangée dédiée aux périodes (en boutons, pas en liste).
        ranges = QHBoxLayout()
        self._win_buttons = {}
        for label in WINDOWS:
            b = QPushButton(f"{label[:-1]} {label[-1]}")  # "120j" -> "120 j"
            b.setCheckable(True)
            b.setChecked(label == self._window)
            b.clicked.connect(lambda _=False, w=label: self._set_window(w))
            self._win_buttons[label] = b
            ranges.addWidget(b)
        ranges.addStretch(1)

        self.entity_view = EntityView()
        self.table_view = TableView()
        self.table_view.row_activated.connect(self._open_detail_from_table)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.entity_view)
        self.stack.addWidget(self.table_view)

        self.status = QLabel("")
        self.status.setStyleSheet("color:#8b93a7;")

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(top)
        layout.addLayout(ranges)
        layout.addWidget(self.stack, stretch=1)
        layout.addWidget(self.status)
        self.setCentralWidget(central)
        self._update_combo_visibility()

    # ---- public API ------------------------------------------------------
    def set_client(self, client) -> None:
        self._client = client
        if self.auto_btn.isChecked():
            self._timer.start()
        self._reload()

    def populate_entities(self, clusters, hosts, vms) -> None:
        # Totaux sockets/cœurs d'un cluster = somme de ses hosts.
        aggregate_cluster_cpu(clusters, hosts)
        # Tri par nom convivial (insensible à la casse).
        clusters = sorted(clusters, key=self._sort_key)
        hosts = sorted(hosts, key=self._sort_key)
        vms = sorted(vms, key=self._sort_key)
        self._clusters, self._hosts, self._vms = clusters, hosts, vms
        self._fill(self.cluster_combo, clusters)
        self._fill(self.vm_combo, vms)
        self._fill_host_cluster_combo(clusters)
        self._refill_host_combo(None)

    def set_perimeter(self, label: str) -> None:
        self._perimeter = label
        if self.perimeter_combo.currentText() != label:
            self.perimeter_combo.setCurrentText(label)
        self._update_combo_visibility()
        self.stack.setCurrentWidget(
            self.table_view if label in _AGG_KIND else self.entity_view
        )
        self._reload()

    def central(self) -> QWidget:
        return self.stack.currentWidget()

    def current_export_widget(self) -> QWidget:
        return self.central()

    # ---- helpers ---------------------------------------------------------
    @staticmethod
    def _sort_key(e: Entity):
        return (e.display or e.name or e.ext_id or "").lower()

    @staticmethod
    def _make_searchable(combo: QComboBox, placeholder: str) -> None:
        combo.setEditable(True)
        combo.setInsertPolicy(QComboBox.NoInsert)
        combo.lineEdit().setPlaceholderText(placeholder)
        completer = QCompleter(combo.model(), combo)
        completer.setFilterMode(Qt.MatchContains)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setCompletionMode(QCompleter.PopupCompletion)
        combo.setCompleter(completer)

    @staticmethod
    def _fill(combo: QComboBox, entities) -> None:
        combo.blockSignals(True)
        combo.clear()
        for e in entities:
            combo.addItem(e.display or e.name or e.ext_id, e)
        combo.blockSignals(False)

    def _fill_host_cluster_combo(self, clusters) -> None:
        self.host_cluster_combo.blockSignals(True)
        self.host_cluster_combo.clear()
        self.host_cluster_combo.addItem("Tous les clusters", None)
        for cl in clusters:
            self.host_cluster_combo.addItem(cl.display or cl.name or cl.ext_id, cl)
        self.host_cluster_combo.blockSignals(False)

    def _refill_host_combo(self, cluster_ext_id) -> None:
        if cluster_ext_id is None:
            hosts = self._hosts
        else:
            hosts = [h for h in self._hosts if h.cluster_ext_id == cluster_ext_id]
        self._fill(self.host_combo, hosts)

    def _on_host_cluster_filter_changed(self) -> None:
        data = self.host_cluster_combo.currentData()
        self._refill_host_combo(data.ext_id if data is not None else None)
        self._reload()

    def _update_combo_visibility(self) -> None:
        src = _SINGLE_SOURCE.get(self._perimeter)
        self.cluster_combo.setVisible(src == "cluster")
        self.host_combo.setVisible(src == "host")
        # Le filtre par cluster n'a de sens que dans « Un host ».
        self.host_cluster_combo.setVisible(self._perimeter == "Un host")
        self.vm_combo.setVisible(src == "vm")

    def _set_window(self, window: str) -> None:
        self._window = window
        for label, b in self._win_buttons.items():
            b.setChecked(label == window)
        self._reload()

    def _toggle_auto(self, on: bool) -> None:
        if on:
            self._timer.start()
            self._reload()  # rafraîchit tout de suite à la reprise
        else:
            self._timer.stop()
        self._update_auto_btn_text()

    def _update_auto_btn_text(self) -> None:
        if self.auto_btn.isChecked():
            self.auto_btn.setText("⏸ Arrêter l'actualisation")
        else:
            self.auto_btn.setText("▶ Démarrer l'actualisation")

    def _current_single_entity(self) -> Entity | None:
        src = _SINGLE_SOURCE.get(self._perimeter)
        combo = {"cluster": self.cluster_combo, "host": self.host_combo, "vm": self.vm_combo}.get(src)
        if combo is None or combo.count() == 0:
            return None
        return combo.currentData()

    def _reload(self) -> None:
        if self._client is None:
            return
        if self._perimeter in _AGG_KIND:
            entities = self._clusters if _AGG_KIND[self._perimeter] == "cluster" else self._hosts
            self._pending = ("agg", None)
            self.status.setText("Chargement…")
            self._worker.run_task(
                lambda c=self._client, es=list(entities), w=self._window: fetch_aggregate(c, es, w)
            )
        else:
            entity = self._current_single_entity()
            if entity is None:
                return
            self._pending = ("entity", entity)
            self.status.setText(f"Chargement de {entity.name}…")
            self._worker.run_task(
                lambda c=self._client, e=entity, w=self._window: fetch_entity_usage(c, e, w)
            )

    def _on_data(self, result) -> None:
        kind = self._pending[0] if self._pending else None
        if kind == "agg":
            self._last_rows = result
            self.table_view.set_rows(result)
            self.table_view.sort_by_cpu_desc()
        elif kind == "entity":
            entity = self._pending[1]
            self._last_entity, self._last_usage = entity, result
            self.entity_view.show_usage(entity, result, self._window)
        self.status.setText("Mis à jour " + _dt.datetime.now().strftime("%H:%M:%S"))

    def _on_error(self, exc) -> None:
        self.status.setText(f"Erreur : {exc}")

    def _open_detail_from_table(self, name: str) -> None:
        pool = self._clusters if _AGG_KIND.get(self._perimeter) == "cluster" else self._hosts
        match = next(
            (e for e in pool if (e.display or e.name or e.ext_id) == name), None
        )
        if match is None:
            return
        if match.kind == "cluster":
            self.set_perimeter("Un cluster")
            combo = self.cluster_combo
        else:
            self.set_perimeter("Un host")
            # Lève tout filtre pour garantir que l'hôte est dans la liste.
            self.host_cluster_combo.setCurrentIndex(0)
            combo = self.host_combo
        idx = combo.findText(name)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    # ---- export ----------------------------------------------------------
    def _suggested_name(self, ext: str) -> str:
        entity = None if self._perimeter in _AGG_KIND else self._current_single_entity()
        return export_filename(self._perimeter, entity, _dt.datetime.now(), ext)

    def _export_image(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer l'image", self._suggested_name(".png"), "PNG (*.png)"
        )
        if path:
            export_widget_png(self.current_export_widget(), path)
            self.status.setText(f"Image enregistrée : {path}")

    def _export_excel(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer l'Excel", self._suggested_name(".xlsx"), "Excel (*.xlsx)"
        )
        if not path:
            return
        if self._perimeter in _AGG_KIND:
            export_aggregate_xlsx(path, self._last_rows)
        elif self._last_entity and self._last_usage:
            export_entity_xlsx(path, self._last_entity, self._last_usage, self._window)
        else:
            QMessageBox.information(self, "Export", "Aucune donnée à exporter pour l'instant.")
            return
        self.status.setText(f"Excel enregistré : {path}")
