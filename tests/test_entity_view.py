"""Tests for the single-entity view (gauges + historical curve)."""
from datetime import datetime, timedelta, timezone

from prismviz.entities import Entity
from prismviz.stats import Series, UsageSeries
from prismviz.ui.entity_view import EntityView

GIB = 1024 ** 3


def _series(values):
    base = datetime(2026, 12, 11, 10, 0, 0, tzinfo=timezone.utc)
    return Series([(base + timedelta(minutes=15 * i), v) for i, v in enumerate(values)])


def _usage(cpu, ram, used_go, storage=None):
    return UsageSeries(
        cpu_pct=_series(cpu),
        ram_pct=_series(ram),
        ram_bytes_used=_series([g * GIB for g in used_go]) if used_go else None,
        ram_total_bytes=256 * GIB,
        storage_pct=_series(storage) if storage else Series(),
        storage_bytes_used=(
            _series([s / 100.0 * 2000 * GIB for s in storage]) if storage else None
        ),
        storage_total_bytes=2000 * GIB if storage else None,
    )


def test_entity_view_updates_gauges(qapp):
    v = EntityView()
    entity = Entity("host", "H1", "node-3", cluster_ext_id="CL1", memory_bytes=256 * GIB)
    v.show_usage(entity, _usage([60, 68], [79, 81], [200, 204]), "24h")
    assert v.cpu_gauge.value_text() == "68%"
    assert v.ram_gauge.value_text() == "81%"
    assert "Go" in v.ram_gauge.caption_text()
    assert v.central_widget() is not None


def test_entity_view_shows_storage(qapp):
    v = EntityView()
    entity = Entity("cluster", "CL1", "prod")
    v.show_usage(entity, _usage([10, 12], [40, 50], [200, 204], storage=[24, 25]), "24h")
    assert v.storage_gauge.value_text() == "25%"
    assert "To" in v.storage_gauge.caption_text()


def test_entity_view_gauge_titles(qapp):
    v = EntityView()
    assert v.cpu_gauge.title_text() == "CPU"
    assert v.ram_gauge.title_text() == "Mémoire"
    assert v.storage_gauge.title_text() == "Stockage"


def test_entity_view_cpu_caption_shows_topology(qapp):
    v = EntityView()
    entity = Entity(
        "host", "H1", "node-3", cluster_ext_id="CL1",
        memory_bytes=256 * GIB, num_cpu_sockets=2, num_cpu_cores=48,
    )
    v.show_usage(entity, _usage([60], [79], [200]), "24h")
    cap = v.cpu_gauge.caption_text()
    assert "2 sockets" in cap and "48 cœurs" in cap


def test_entity_view_vm_cpu_caption_shows_vcpu(qapp):
    # Sous la jauge CPU d'une VM : le nombre de vCPU (sockets × cœurs).
    v = EntityView()
    vm = Entity("vm", "V1", "web", memory_bytes=8 * GIB,
                num_cpu_sockets=2, num_cpu_cores=2)
    v.show_usage(vm, _usage([5], [30], [2]), "1h")
    assert v.cpu_gauge.caption_text() == "4 vCPU"


def test_entity_view_vm_removes_storage_from_legend(qapp):
    v = EntityView()
    host = Entity("host", "H1", "node-3", cluster_ext_id="CL1", memory_bytes=256 * GIB)
    v.show_usage(host, _usage([60], [79], [200], storage=[25]), "24h")
    assert "Stockage %" in v.legend_labels()

    vm = Entity("vm", "V1", "web", memory_bytes=8 * GIB)
    v.show_usage(vm, _usage([5], [30], [2]), "1h")
    assert "Stockage %" not in v.legend_labels()


def test_entity_view_title_uses_display_name(qapp):
    v = EntityView()
    entity = Entity(
        "host", "H1", "HOST-WIN-A1",
        display="Host Windows #1 Site A - HOST-WIN-A1",
        memory_bytes=256 * GIB,
    )
    v.show_usage(entity, _usage([60], [79], [200]), "1h")
    assert "Host Windows #1 Site A" in v._title.text()


def test_entity_view_empty_series_no_crash(qapp):
    v = EntityView()
    entity = Entity("host", "H9", "node-9", cluster_ext_id="CL1")
    v.show_usage(entity, _usage([], [], None), "1h")
    assert v.cpu_gauge.value_text() == "—"
    assert v.ram_gauge.value_text() == "—"
