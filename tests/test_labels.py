"""Tests for the friendly display-name mapping (clusters & hosts)."""
from prismviz.labels import display_name, CLUSTER_LABELS, HOST_LABELS


def test_cluster_display_names():
    assert display_name("cluster", "CLUSTER-WIN-A") == \
        "Cluster Windows Site A - CLUSTER-WIN-A"
    assert display_name("cluster", "CLUSTER-QW") == \
        "Cluster Quorum/Witness - CLUSTER-QW"


def test_host_display_names():
    assert display_name("host", "HOST-WIN-A1") == \
        "Host Windows #1 Site A - HOST-WIN-A1"
    assert display_name("host", "HOST-LNX-B4") == \
        "Host Linux #4 Site B - HOST-LNX-B4"


def test_host_linux_fifth_node_is_numbered_5():
    # 0205 est le 5e nœud Linux (corrige le « #4 » en double de la liste).
    assert display_name("host", "HOST-LNX-A5") == \
        "Host Linux #5 Site A - HOST-LNX-A5"
    assert display_name("host", "HOST-LNX-B5") == \
        "Host Linux #5 Site B - HOST-LNX-B5"


def test_quorum_hosts_use_01xx_codes():
    # Vrais noms = 01xx (d'après l'API), pas 09xx.
    assert display_name("host", "HOST-QW-1") == \
        "Host QuorumWitness #1 - HOST-QW-1"
    assert display_name("host", "HOST-QW-3") == \
        "Host QuorumWitness #3 - HOST-QW-3"


def test_unknown_name_returns_raw():
    assert display_name("host", "UNKNOWN-01") == "UNKNOWN-01"
    assert display_name("cluster", "WHATEVER") == "WHATEVER"
    assert display_name("vm", "CLUSTER-WIN-A") == "CLUSTER-WIN-A"  # pas de map VM
    assert display_name("host", None) is None


def test_label_tables_are_complete():
    assert len(CLUSTER_LABELS) == 11
    assert len(HOST_LABELS) == 41  # 4+4+5+5+4+4+3+3+3+3+3 (incluant Quorum)
