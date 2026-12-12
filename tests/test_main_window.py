"""Tests for the main window: perimeter routing and view swapping."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox

from prismviz.entities import Entity
from prismviz.ui.main_window import MainWindow
from prismviz.ui.entity_view import EntityView
from prismviz.ui.table_view import TableView

GIB = 1024 ** 3


def _entities():
    clusters = [Entity("cluster", "CL1", "PROD-01"), Entity("cluster", "CL2", "DR-02")]
    hosts = [
        Entity("host", "H1", "node-1", cluster_ext_id="CL1", memory_bytes=256 * GIB),
        Entity("host", "H2", "node-2", cluster_ext_id="CL1", memory_bytes=128 * GIB),
    ]
    vms = [Entity("vm", "V1", "web-01", cluster_ext_id="CL1", memory_bytes=8 * GIB)]
    return clusters, hosts, vms


def test_perimeter_switches_view(qapp):
    w = MainWindow()
    w.populate_entities(*_entities())

    w.set_perimeter("Tous les hosts")
    assert isinstance(w.central(), TableView)

    w.set_perimeter("Une VM")
    assert isinstance(w.central(), EntityView)

    w.set_perimeter("Tous les clusters")
    assert isinstance(w.central(), TableView)

    w.set_perimeter("Un cluster")
    assert isinstance(w.central(), EntityView)


def test_export_widget_is_current_view(qapp):
    w = MainWindow()
    w.populate_entities(*_entities())
    w.set_perimeter("Tous les hosts")
    assert w.current_export_widget() is w.central()


def test_populate_fills_combos(qapp):
    w = MainWindow()
    w.populate_entities(*_entities())
    w.set_perimeter("Un host")
    # host combo now lists the two hosts
    assert w.host_combo.count() == 2
    assert w.host_combo.itemText(0) == "node-1"


def test_vm_combo_sorted_alphabetically(qapp):
    w = MainWindow()
    vms = [
        Entity("vm", "V2", "zeta-app", memory_bytes=4 * GIB),
        Entity("vm", "V1", "Alpha-db", memory_bytes=4 * GIB),
        Entity("vm", "V3", "mike-web", memory_bytes=4 * GIB),
    ]
    w.populate_entities([], [], vms)
    names = [w.vm_combo.itemText(i) for i in range(w.vm_combo.count())]
    assert names == ["Alpha-db", "mike-web", "zeta-app"]  # insensible à la casse


def test_vm_combo_is_editable_with_contains_completer(qapp):
    w = MainWindow()
    w.populate_entities(*_entities())
    assert w.vm_combo.isEditable()
    assert w.vm_combo.insertPolicy() == QComboBox.NoInsert
    comp = w.vm_combo.completer()
    assert comp is not None
    assert comp.filterMode() == Qt.MatchContains
    assert comp.caseSensitivity() == Qt.CaseInsensitive


def test_cluster_and_host_combos_are_searchable(qapp):
    w = MainWindow()
    w.populate_entities(*_entities())
    for combo in (w.cluster_combo, w.host_combo):
        assert combo.isEditable()
        assert combo.completer().filterMode() == Qt.MatchContains
        assert combo.completer().caseSensitivity() == Qt.CaseInsensitive


def _named_entities():
    clusters = [
        Entity("cluster", "CL1", "CLUSTER-WIN-A"),
        Entity("cluster", "CL2", "CLUSTER-WIN-B"),
    ]
    hosts = [
        Entity("host", "H1", "HOST-WIN-A1", cluster_ext_id="CL1"),
        Entity("host", "H2", "HOST-WIN-A2", cluster_ext_id="CL1"),
        Entity("host", "H3", "HOST-WIN-B1", cluster_ext_id="CL2"),
    ]
    vms = [Entity("vm", "V1", "web-01")]
    return clusters, hosts, vms


def test_combos_show_display_names(qapp):
    w = MainWindow()
    w.populate_entities(*_named_entities())
    w.set_perimeter("Un cluster")
    cl_names = [w.cluster_combo.itemText(i) for i in range(w.cluster_combo.count())]
    assert "Cluster Windows Site A - CLUSTER-WIN-A" in cl_names
    w.set_perimeter("Un host")
    host_names = [w.host_combo.itemText(i) for i in range(w.host_combo.count())]
    assert "Host Windows #1 Site A - HOST-WIN-A1" in host_names


def test_host_cluster_filter_restricts_hosts(qapp):
    w = MainWindow()
    w.populate_entities(*_named_entities())
    w.set_perimeter("Un host")
    assert w.host_combo.count() == 3  # tous les hosts au départ
    assert w.host_cluster_combo.itemText(0) == "Tous les clusters"
    assert w.host_cluster_combo.itemData(0) is None

    idx = next(
        i for i in range(w.host_cluster_combo.count())
        if w.host_cluster_combo.itemData(i) is not None
        and w.host_cluster_combo.itemData(i).ext_id == "CL1"
    )
    w.host_cluster_combo.setCurrentIndex(idx)
    assert w.host_combo.count() == 2
    names = [w.host_combo.itemText(i) for i in range(w.host_combo.count())]
    assert all("Site A" in n for n in names)


def test_host_cluster_combo_visible_only_in_un_host(qapp):
    w = MainWindow()
    w.populate_entities(*_named_entities())
    w.set_perimeter("Un host")
    assert not w.host_cluster_combo.isHidden()
    w.set_perimeter("Un cluster")
    assert w.host_cluster_combo.isHidden()


def test_time_range_buttons_cover_all_windows(qapp):
    from prismviz.stats import WINDOWS
    w = MainWindow()
    assert set(w._win_buttons.keys()) == set(WINDOWS.keys())
    assert w._win_buttons["5m"].text() == "5 m"
    assert w._win_buttons["120j"].text() == "120 j"
    assert w._win_buttons["1a"].text() == "1 a"
    assert w._win_buttons["2h"].text() == "2 h"


def test_auto_refresh_button_controls_timer(qapp):
    w = MainWindow()
    assert w.auto_btn.isCheckable()
    assert w.auto_btn.isChecked()  # auto activé par défaut
    w.auto_btn.setChecked(False)
    assert not w._timer.isActive()
    assert "Démarrer" in w.auto_btn.text()
    w.auto_btn.setChecked(True)
    assert w._timer.isActive()
    assert "Arrêter" in w.auto_btn.text()


def test_export_buttons_are_renamed(qapp):
    w = MainWindow()
    assert "Export Image" in w.btn_img.text()
    assert "Export Excel" in w.btn_xls.text()
