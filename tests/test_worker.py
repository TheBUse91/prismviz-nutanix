"""Tests for the aggregate fetch helper (QThread Worker exercised in UI tasks)."""
from datetime import datetime, timezone

import prismviz.worker as worker
from prismviz.entities import Entity
from prismviz.stats import Series, UsageSeries, StatsUnavailable

T = datetime(2026, 12, 11, 10, 0, 0, tzinfo=timezone.utc)
GIB = 1024 ** 3


def test_fetch_aggregate_handles_unavailable(monkeypatch):
    ok = Entity("host", "H1", "node-1", cluster_ext_id="CL1", memory_bytes=256 * GIB)
    ko = Entity("host", "H2", "node-2", cluster_ext_id="CL1", memory_bytes=128 * GIB)

    def fake_fetch(c, entity, window, now=None):
        if entity.ext_id == "H2":
            raise StatsUnavailable("nope")
        return UsageSeries(
            cpu_pct=Series([(T, 68.0)]),
            ram_pct=Series([(T, 81.0)]),
            ram_bytes_used=Series([(T, 204 * GIB)]),
            ram_total_bytes=256 * GIB,
        )

    monkeypatch.setattr(worker, "fetch_entity_usage", fake_fetch)

    rows = worker.fetch_aggregate(object(), [ok, ko], "24h")
    assert [r.name for r in rows] == ["node-1", "node-2"]
    assert rows[0].cpu_pct == 68.0
    assert round(rows[0].ram_go_used) == 204
    # Unavailable entity: no CPU/RAM, but total still known from config.
    assert rows[1].cpu_pct is None
    assert rows[1].ram_pct is None
    assert round(rows[1].ram_go_total) == 128


def test_fetch_aggregate_retries_transient_empty(monkeypatch):
    # Un host renvoie des séries vides deux fois (erreur transitoire) puis
    # les vraies données : l'agrégat doit réessayer et finir avec la valeur.
    monkeypatch.setattr(worker, "_AGG_RETRY_SLEEP", 0)
    e = Entity("host", "H1", "node-1", cluster_ext_id="CL1", memory_bytes=256 * GIB)
    calls = {"n": 0}

    def flaky_fetch(c, entity, window, now=None):
        calls["n"] += 1
        if calls["n"] < 3:
            return UsageSeries(
                cpu_pct=Series(), ram_pct=Series(),
                ram_bytes_used=None, ram_total_bytes=None,
            )
        return UsageSeries(
            cpu_pct=Series([(T, 68.0)]),
            ram_pct=Series([(T, 81.0)]),
            ram_bytes_used=Series([(T, 204 * GIB)]),
            ram_total_bytes=256 * GIB,
        )

    monkeypatch.setattr(worker, "fetch_entity_usage", flaky_fetch)
    rows = worker.fetch_aggregate(object(), [e], "24h")
    assert calls["n"] == 3
    assert rows[0].cpu_pct == 68.0


def test_fetch_aggregate_unavailable_not_retried(monkeypatch):
    # Une indisponibilité réelle (404) ne doit PAS être réessayée.
    monkeypatch.setattr(worker, "_AGG_RETRY_SLEEP", 0)
    e = Entity("host", "H2", "node-2", cluster_ext_id="CL1", memory_bytes=128 * GIB)
    calls = {"n": 0}

    def gone(c, entity, window, now=None):
        calls["n"] += 1
        raise StatsUnavailable("404")

    monkeypatch.setattr(worker, "fetch_entity_usage", gone)
    rows = worker.fetch_aggregate(object(), [e], "24h")
    assert calls["n"] == 1
    assert rows[0].cpu_pct is None


def test_fetch_aggregate_uses_display_name(monkeypatch):
    monkeypatch.setattr(worker, "_AGG_RETRY_SLEEP", 0)
    e = Entity(
        "host", "H1", "HOST-WIN-A1",
        display="Host Windows #1 Site A - HOST-WIN-A1",
        memory_bytes=256 * GIB,
    )

    def fake_fetch(c, entity, window, now=None):
        return UsageSeries(
            cpu_pct=Series([(T, 10.0)]), ram_pct=Series([(T, 20.0)]),
            ram_bytes_used=Series([(T, 50 * GIB)]), ram_total_bytes=256 * GIB,
        )

    monkeypatch.setattr(worker, "fetch_entity_usage", fake_fetch)
    rows = worker.fetch_aggregate(object(), [e], "1h")
    assert rows[0].name == "Host Windows #1 Site A - HOST-WIN-A1"


def test_fetch_aggregate_includes_storage(monkeypatch):
    e = Entity("cluster", "CL1", "prod")

    def fake_fetch(c, entity, window, now=None):
        return UsageSeries(
            cpu_pct=Series([(T, 10.0)]),
            ram_pct=Series([(T, 50.0)]),
            ram_bytes_used=Series([(T, 500 * GIB)]),
            ram_total_bytes=1000 * GIB,
            storage_pct=Series([(T, 25.0)]),
            storage_bytes_used=Series([(T, 500 * GIB)]),
            storage_total_bytes=2000 * GIB,
        )

    monkeypatch.setattr(worker, "fetch_entity_usage", fake_fetch)
    rows = worker.fetch_aggregate(object(), [e], "1h")
    assert round(rows[0].storage_pct) == 25
    assert rows[0].storage_total_bytes == 2000 * GIB
    assert rows[0].storage_used_bytes == 500 * GIB
