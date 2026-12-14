"""Tests for entity listing (clusters / hosts / VMs config)."""
from prismviz.entities import (
    Entity,
    list_clusters,
    list_hosts,
    list_vms,
    aggregate_cluster_cpu,
    _fetch_all,
)
from tests.fixtures.config_samples import (
    CLUSTERS_PAGE,
    HOSTS_PAGE,
    HOSTS_PAGE_UUID,
    VMS_PAGE,
    paged,
)


class FakeResp:
    def __init__(self, data):
        self._d = data

    def json(self):
        return self._d


class FakeClient:
    """Returns one page per `$page` index; records calls."""

    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def get(self, path, params=None):
        self.calls.append((path, params))
        idx = (params or {}).get("$page", 0)
        page = self.pages[idx] if idx < len(self.pages) else {"data": []}
        return FakeResp(page)


def test_list_hosts_parses_fields():
    c = FakeClient([HOSTS_PAGE])
    hosts = list_hosts(c)
    assert [h.name for h in hosts] == ["NTNX-node-01", "NTNX-node-02"]
    assert hosts[0].ext_id == "H1"
    assert hosts[0].cluster_ext_id == "CL1"
    assert hosts[0].memory_bytes == 274877906944
    assert hosts[0].num_cpu_cores == 24
    assert hosts[0].num_cpu_sockets == 2
    assert hosts[0].display == "NTNX-node-01"  # code inconnu -> nom brut
    assert all(h.kind == "host" for h in hosts)


def test_list_hosts_sets_friendly_display_name():
    c = FakeClient([{
        "data": [{"hostName": "HOST-WIN-A1", "extId": "HX", "cluster": {"uuid": "C"}}],
        "metadata": {},
    }])
    hosts = list_hosts(c)
    assert hosts[0].display == "Host Windows #1 Site A - HOST-WIN-A1"


def test_list_clusters_sets_friendly_display_name():
    c = FakeClient([{
        "data": [{"name": "CLUSTER-LNX-A", "extId": "CX"}],
        "metadata": {},
    }])
    clusters = list_clusters(c)
    assert clusters[0].display == "Cluster Linux Site A - CLUSTER-LNX-A"


def test_aggregate_cluster_cpu_sums_member_hosts():
    # Le total sockets/cœurs d'un cluster = somme de ses hosts.
    clusters = [Entity("cluster", "CL1", "prod"), Entity("cluster", "CL2", "dr")]
    hosts = [
        Entity("host", "H1", "n1", cluster_ext_id="CL1", num_cpu_sockets=2, num_cpu_cores=24),
        Entity("host", "H2", "n2", cluster_ext_id="CL1", num_cpu_sockets=2, num_cpu_cores=16),
        Entity("host", "H3", "n3", cluster_ext_id="CL2", num_cpu_sockets=2, num_cpu_cores=20),
    ]
    aggregate_cluster_cpu(clusters, hosts)
    assert clusters[0].num_cpu_sockets == 4
    assert clusters[0].num_cpu_cores == 40
    assert clusters[1].num_cpu_sockets == 2
    assert clusters[1].num_cpu_cores == 20


def test_list_hosts_cluster_ref_by_uuid():
    # PC 7.6 référence le cluster du host par `uuid`, pas `extId`.
    c = FakeClient([HOSTS_PAGE_UUID])
    hosts = list_hosts(c)
    assert hosts[0].cluster_ext_id == "CLU-UUID-1"


def test_list_clusters_parses_fields():
    c = FakeClient([CLUSTERS_PAGE])
    clusters = list_clusters(c)
    assert [cl.name for cl in clusters] == ["PROD-CLUSTER-01", "DR-CLUSTER-02"]
    assert clusters[0].ext_id == "CL1"
    assert all(cl.kind == "cluster" for cl in clusters)


def test_list_vms_parses_memory_bytes():
    c = FakeClient([VMS_PAGE])
    vms = list_vms(c)
    assert vms[0].name == "web-01"
    assert vms[0].ext_id == "V1"
    assert vms[0].memory_bytes == 8589934592
    assert vms[0].kind == "vm"


def test_list_vms_parses_vcpu_topology():
    # Pour une VM, sockets = numSockets et cœurs = numCoresPerSocket,
    # d'où vCPU = sockets × cœurs.
    c = FakeClient([VMS_PAGE])
    vms = list_vms(c)
    assert vms[0].num_cpu_sockets == 2
    assert vms[0].num_cpu_cores == 2


def test_fetch_all_follows_pages():
    c = FakeClient(paged(total=140, per_page=100))
    items = _fetch_all(c, "clustermgmt/v4.0/config/hosts", page_size=100)
    assert len(items) == 140
    assert len(c.calls) == 2  # page 0 (100) then page 1 (40)


def test_fetch_all_single_short_page_one_call():
    c = FakeClient(paged(total=10, per_page=100))
    items = _fetch_all(c, "x", page_size=100)
    assert len(items) == 10
    assert len(c.calls) == 1


def test_entity_tolerates_missing_keys():
    c = FakeClient([{"data": [{"extId": "H9"}], "metadata": {}}])
    hosts = list_hosts(c)
    assert hosts[0].ext_id == "H9"
    assert hosts[0].name is None
    assert hosts[0].memory_bytes is None
