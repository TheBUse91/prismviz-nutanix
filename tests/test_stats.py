"""Tests for v4 stats fetching + CPU/RAM normalization (the core)."""
from datetime import datetime, timezone

import pytest

from prismviz.entities import Entity
from prismviz.prism_client import PrismError
from prismviz.stats import (
    WINDOWS,
    Series,
    UsageSeries,
    StatsUnavailable,
    ppm_to_pct,
    bytes_to_go,
    extract_series,
    extract_vm_series,
    time_range,
    fetch_entity_usage,
    format_capacity,
    format_cpu_topology,
    format_vcpu,
)
from tests.fixtures.stats_samples import (
    HOST_STATS_TOPLEVEL,
    VM_STATS_NESTED,
    EMPTY_STATS,
    CLUSTER_STATS_REAL,
    VM_STATS_REAL,
)

GIB = 1024 ** 3


class FakeResp:
    def __init__(self, data, status_code=200):
        self._d = data
        self.status_code = status_code
        self.text = ""

    def json(self):
        return self._d


class FakeClient:
    def __init__(self, resp):
        self.resp = resp
        self.calls = []

    def get(self, path, params=None):
        self.calls.append((path, params))
        return self.resp


def test_ppm_to_pct():
    assert ppm_to_pct(680000) == 68.0


def test_bytes_to_go():
    assert round(bytes_to_go(204 * 1024 ** 3), 1) == 204.0


def test_extract_series_top_level():
    s = extract_series(HOST_STATS_TOPLEVEL, ["hypervisorCpuUsagePpm"])
    assert len(s.points) == 2
    assert s.last() == 680000.0


def test_extract_series_nested_under_stats():
    s = extract_series(VM_STATS_NESTED, ["hypervisorCpuUsagePpm"])
    assert len(s.points) == 1
    assert s.last() == 680000.0


def test_extract_series_missing_key_returns_empty():
    s = extract_series(EMPTY_STATS, ["hypervisorCpuUsagePpm"])
    assert s.points == []
    assert s.last() is None


def test_extract_series_uses_first_present_candidate():
    s = extract_series(HOST_STATS_TOPLEVEL, ["cpuUsagePpm", "hypervisorCpuUsagePpm"])
    assert s.last() == 680000.0


def test_time_range_window_24h():
    now = datetime(2026, 12, 11, 12, 0, 0, tzinfo=timezone.utc)
    start, end = time_range("24h", now)
    d = datetime.fromisoformat(end) - datetime.fromisoformat(start)
    assert d.total_seconds() == 86400


def test_windows_include_all_requested_ranges():
    expected = [
        "5m", "15m", "30m", "45m", "1h", "2h", "6h", "12h", "24h",
        "7j", "14j", "30j", "60j", "120j", "240j", "1a",
    ]
    assert list(WINDOWS.keys()) == expected  # ordre croissant préservé
    for label in expected:
        span, interval = WINDOWS[label]
        assert span > 0 and interval > 0


def test_time_range_new_windows():
    now = datetime(2026, 12, 11, 12, 0, 0, tzinfo=timezone.utc)
    assert (datetime.fromisoformat(time_range("5m", now)[1])
            - datetime.fromisoformat(time_range("5m", now)[0])).total_seconds() == 300
    start, end = time_range("1a", now)
    d = datetime.fromisoformat(end) - datetime.fromisoformat(start)
    assert d.total_seconds() == 365 * 86400


def test_fetch_entity_usage_host_url_and_params():
    host = Entity("host", "H1", "node-1", cluster_ext_id="CL1", memory_bytes=10)
    c = FakeClient(FakeResp(HOST_STATS_TOPLEVEL))
    fetch_entity_usage(c, host, "24h", now=datetime(2026, 12, 11, tzinfo=timezone.utc))
    path, params = c.calls[-1]
    assert path == "clustermgmt/v4.0/stats/clusters/CL1/hosts/H1"
    assert params["$statType"] == "AVG"
    assert params["$samplingInterval"] == WINDOWS["24h"][1]


def test_fetch_entity_usage_cluster_and_vm_urls():
    c1 = FakeClient(FakeResp(HOST_STATS_TOPLEVEL))
    fetch_entity_usage(c1, Entity("cluster", "CL1", "c"), "1h")
    assert c1.calls[-1][0] == "clustermgmt/v4.0/stats/clusters/CL1"

    c2 = FakeClient(FakeResp(VM_STATS_NESTED))
    fetch_entity_usage(c2, Entity("vm", "V1", "v"), "1h")
    assert c2.calls[-1][0] == "vmm/v4.0/ahv/stats/vms/V1"


def test_fetch_entity_usage_404_raises_stats_unavailable():
    c = FakeClient(FakeResp({}, status_code=404))
    with pytest.raises(StatsUnavailable):
        fetch_entity_usage(c, Entity("vm", "V1", "v"), "1h")
    assert issubclass(StatsUnavailable, PrismError)


def test_usage_last_values_and_go():
    host = Entity("host", "H1", "node-1", cluster_ext_id="CL1", memory_bytes=219046000000)
    c = FakeClient(FakeResp(HOST_STATS_TOPLEVEL))
    u = fetch_entity_usage(c, host, "24h")
    assert u.cpu_pct.last() == 68.0
    assert u.ram_pct.last() == 81.0
    assert u.ram_total_bytes == 219046000000
    # RAM (Go) utilisé est DÉRIVÉ de RAM % × total : 81 % × 204 Go ≈ 165 Go.
    assert round(bytes_to_go(u.ram_bytes_used.last()), 0) == 165


def test_usage_cluster_aggregate_memory_and_capacity():
    # Cluster sans memory_bytes en config : le total vient des stats
    # (memoryCapacityBytes) et le % de aggregateHypervisorMemoryUsagePpm.
    cluster = Entity("cluster", "CL1", "prod")
    c = FakeClient(FakeResp(CLUSTER_STATS_REAL))
    u = fetch_entity_usage(c, cluster, "1h")
    assert u.cpu_pct.last() == 12.0
    assert u.ram_pct.last() == 50.0
    assert u.ram_total_bytes == 1000 * GIB
    assert round(bytes_to_go(u.ram_bytes_used.last()), 0) == 500


def test_fetch_entity_usage_vm_adds_select_param():
    c = FakeClient(FakeResp(VM_STATS_REAL))
    u = fetch_entity_usage(c, Entity("vm", "V1", "web", memory_bytes=8 * GIB), "1h")
    path, params = c.calls[-1]
    assert path == "vmm/v4.0/ahv/stats/vms/V1"
    # $select=stats est obligatoire ET ramène les horodatages (sans eux,
    # les tuples n'ont pas de timestamp et aucune série n'est construite).
    assert params["$select"] == "stats"
    # Métriques sous forme de liste de tuples ; total via configuredMemoryBytes.
    assert u.cpu_pct.last() == 5.0
    assert u.ram_pct.last() == 30.0
    assert u.ram_total_bytes == 8 * GIB
    assert round(bytes_to_go(u.ram_bytes_used.last()), 1) == round(0.30 * 8, 1)


def test_extract_vm_series_tuple_list():
    # data["stats"] est une liste de tuples : on lit la métrique en clé directe,
    # on ignore les tuples de métadonnées, et on trie par horodatage.
    cpu = extract_vm_series(VM_STATS_REAL, ["hypervisorCpuUsagePpm"])
    assert len(cpu.points) == 2  # les 2 tuples de métadonnées sont ignorés
    ts = [t for t, _ in cpu.points]
    assert ts == sorted(ts)
    assert cpu.last() == 50000.0  # tuple le plus récent

    # RAM % privilégie memoryUsagePpm (pas le hypervisorMemoryUsagePpm=100%).
    ram = extract_vm_series(
        VM_STATS_REAL, ["aggregateHypervisorMemoryUsagePpm", "memoryUsagePpm"]
    )
    assert ram.last() == 300000.0


def test_extract_vm_series_dict_shape_returns_empty():
    # Forme cluster/host (dict) passée au parseur VM -> série vide, pas d'erreur.
    assert extract_vm_series(VM_STATS_NESTED, ["hypervisorCpuUsagePpm"]).points == []


def test_cluster_and_host_requests_have_no_select():
    c = FakeClient(FakeResp(CLUSTER_STATS_REAL))
    fetch_entity_usage(c, Entity("cluster", "CL1", "c"), "1h")
    assert "$select" not in c.calls[-1][1]


def test_extract_series_sorted_ascending():
    # Réponse réelle : points du plus récent au plus ancien -> on les trie.
    s = extract_series(CLUSTER_STATS_REAL, ["hypervisorCpuUsagePpm"])
    ts = [t for t, _ in s.points]
    assert ts == sorted(ts)
    assert s.last() == 120000.0  # le plus récent


def test_usage_cluster_has_storage():
    cluster = Entity("cluster", "CL1", "prod")
    c = FakeClient(FakeResp(CLUSTER_STATS_REAL))
    u = fetch_entity_usage(c, cluster, "1h")
    assert u.storage_pct.last() == 25.0  # 500 / 2000
    assert u.storage_total_bytes == 2000 * GIB
    assert round(bytes_to_go(u.storage_bytes_used.last())) == 500


def test_usage_vm_has_no_storage():
    c = FakeClient(FakeResp(VM_STATS_REAL))
    u = fetch_entity_usage(c, Entity("vm", "V1", "web", memory_bytes=8 * GIB), "1h")
    assert u.storage_pct.points == []
    assert u.storage_bytes_used is None
    assert u.storage_total_bytes is None


def test_format_cpu_topology():
    assert format_cpu_topology(2, 48) == "2 sockets · 48 cœurs"
    assert format_cpu_topology(1, 24) == "1 socket · 24 cœurs"
    assert format_cpu_topology(None, 48) == "48 cœurs"
    assert format_cpu_topology(2, None) == "2 sockets"
    assert format_cpu_topology(None, None) == ""


def test_format_vcpu():
    # vCPU = sockets × cœurs par socket.
    assert format_vcpu(2, 2) == "4 vCPU"
    assert format_vcpu(1, 1) == "1 vCPU"
    assert format_vcpu(4, 8) == "32 vCPU"
    # Topologie incomplète ou inconnue -> rien.
    assert format_vcpu(2, None) == ""
    assert format_vcpu(None, 4) == ""
    assert format_vcpu(None, None) == ""


def test_format_capacity_auto_unit():
    assert format_capacity(500 * GIB) == "500 Go"
    s = format_capacity(3 * 1024 ** 4)  # 3 To
    assert s.endswith("To") and s.startswith("3")
    assert format_capacity(None) == "—"


def test_usage_empty_series_no_crash():
    host = Entity("host", "H9", "node-9", cluster_ext_id="CL1")
    c = FakeClient(FakeResp(EMPTY_STATS))
    u = fetch_entity_usage(c, host, "1h")
    assert u.cpu_pct.last() is None
    assert u.ram_pct.last() is None
    assert u.ram_bytes_used is None
