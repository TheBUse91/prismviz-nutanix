"""Sample Prism Central v4 stats responses (shape mirrored from the API).

Each metric is a list of {timestamp, value} pairs. CPU/RAM usage are in ppm
(parts per million): 680000 ppm == 68.0 %.
"""

TS = ["2026-12-11T09:45:00+00:00", "2026-12-11T10:00:00+00:00"]

# Metric keys at the top level of `data`.
HOST_STATS_TOPLEVEL = {
    "data": {
        "extId": "H1",
        "hypervisorCpuUsagePpm": [
            {"timestamp": TS[0], "value": 600000},
            {"timestamp": TS[1], "value": 680000},
        ],
        "memoryUsagePpm": [
            {"timestamp": TS[0], "value": 790000},
            {"timestamp": TS[1], "value": 810000},
        ],
        "memoryUsageBytes": [
            {"timestamp": TS[0], "value": 212000000000},
            {"timestamp": TS[1], "value": 219046000000},  # ~204 GiB
        ],
    }
}

# Same metrics but nested under data["stats"] (VM-style envelope).
VM_STATS_NESTED = {
    "data": {
        "extId": "V1",
        "stats": {
            "hypervisorCpuUsagePpm": [{"timestamp": TS[1], "value": 680000}],
            "memoryUsagePpm": [{"timestamp": TS[1], "value": 810000}],
        },
    }
}

EMPTY_STATS = {"data": {"extId": "H9"}}

_GIB = 1024 ** 3

# Real-shape cluster stats (noms confirmés sur PC 7.6) : % mémoire via
# aggregateHypervisorMemoryUsagePpm, total via memoryCapacityBytes, et points
# renvoyés du plus récent au plus ancien (comme l'API réelle).
CLUSTER_STATS_REAL = {
    "data": {
        "extId": "CL1",
        "hypervisorCpuUsagePpm": [
            {"timestamp": "2026-12-12T10:14:00Z", "value": 120000},
            {"timestamp": "2026-12-12T10:13:00Z", "value": 100000},
        ],
        "aggregateHypervisorMemoryUsagePpm": [
            {"timestamp": "2026-12-12T10:14:00Z", "value": 500000},
            {"timestamp": "2026-12-12T10:13:00Z", "value": 480000},
        ],
        "memoryCapacityBytes": [
            {"timestamp": "2026-12-12T10:14:00Z", "value": 1000 * _GIB},
        ],
        "storageUsageBytes": [
            {"timestamp": "2026-12-12T10:14:00Z", "value": 500 * _GIB},
            {"timestamp": "2026-12-12T10:13:00Z", "value": 480 * _GIB},
        ],
        "storageCapacityBytes": [
            {"timestamp": "2026-12-12T10:14:00Z", "value": 2000 * _GIB},
        ],
    }
}

# Real-shape VM stats (confirmé sur PC 7.6 via $select=stats) : data["stats"]
# est une LISTE de tuples horodatés, métriques en clés directes — forme
# différente des clusters/hosts. Les premiers tuples ne portent pas de
# métriques (métadonnées), et les points sont triés par horodatage croissant.
VM_STATS_REAL = {
    "data": {
        "extId": "V1",
        "stats": [
            # tuples de métadonnées, sans CPU/RAM (comme l'API réelle)
            {"timestamp": "2026-10-14T12:55:23Z", "cluster": "CL1",
             "hypervisorType": "kKvm"},
            {"timestamp": "2026-11-04T10:51:01Z",
             "memoryReservedBytes": 8 * _GIB},
            # tuples réels : donnés du plus récent au plus ancien
            {"timestamp": "2026-12-12T10:14:00Z", "hypervisorCpuUsagePpm": 50000,
             "memoryUsagePpm": 300000, "hypervisorMemoryUsagePpm": 1000000,
             "configuredMemoryBytes": 8 * _GIB},
            {"timestamp": "2026-12-12T10:13:00Z", "hypervisorCpuUsagePpm": 40000,
             "memoryUsagePpm": 290000, "hypervisorMemoryUsagePpm": 1000000,
             "configuredMemoryBytes": 8 * _GIB},
        ],
    }
}
