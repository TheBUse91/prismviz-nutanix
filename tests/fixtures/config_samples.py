"""Sample Prism Central v4 config responses (shape mirrored from the API)."""

CLUSTERS_PAGE = {
    "data": [
        {"name": "PROD-CLUSTER-01", "extId": "CL1"},
        {"name": "DR-CLUSTER-02", "extId": "CL2"},
    ],
    "metadata": {"totalAvailableResults": 2},
}

HOSTS_PAGE = {
    "data": [
        {
            "hostName": "NTNX-node-01",
            "extId": "H1",
            "cluster": {"extId": "CL1"},
            "memorySizeBytes": 274877906944,  # 256 GiB
            "numberOfCpuCores": 24,
            "numberOfCpuSockets": 2,
        },
        {
            "hostName": "NTNX-node-02",
            "extId": "H2",
            "cluster": {"extId": "CL1"},
            "memorySizeBytes": 137438953472,  # 128 GiB
            "numberOfCpuCores": 16,
            "numberOfCpuSockets": 2,
        },
    ],
    "metadata": {"totalAvailableResults": 2},
}

VMS_PAGE = {
    "data": [
        {
            "name": "web-01",
            "extId": "V1",
            "cluster": {"extId": "CL1"},
            "memorySizeBytes": 8589934592,  # 8 GiB
            "numSockets": 2,
            "numCoresPerSocket": 2,
        },
    ],
    "metadata": {"totalAvailableResults": 1},
}


# Host dont le cluster est référencé par `uuid` (forme réelle PC 7.6),
# et non par `extId`.
HOSTS_PAGE_UUID = {
    "data": [
        {
            "hostName": "NTNX-node-x",
            "extId": "HX",
            "cluster": {"name": "PROD", "uuid": "CLU-UUID-1"},
            "memorySizeBytes": 10,
            "numberOfCpuCores": 4,
        },
    ],
    "metadata": {"totalAvailableResults": 1},
}


def paged(total, per_page):
    """Build a list of page dicts, each with `per_page` dummy items."""
    pages = []
    made = 0
    while made < total:
        n = min(per_page, total - made)
        pages.append(
            {
                "data": [{"extId": f"E{made + i}", "name": f"e{made + i}"} for i in range(n)],
                "metadata": {"totalAvailableResults": total},
            }
        )
        made += n
    return pages
