"""Listes d'entités Prism Central (clusters, hosts, VMs) via l'API v4 config.

Sert à peupler les sélecteurs de l'interface. Lecture seule.
"""
from __future__ import annotations

from dataclasses import dataclass

from .labels import display_name


@dataclass
class Entity:
    kind: str  # "cluster" | "host" | "vm"
    ext_id: str | None
    name: str | None
    cluster_ext_id: str | None = None
    memory_bytes: int | None = None
    num_cpu_cores: int | None = None
    num_cpu_sockets: int | None = None
    display: str | None = None  # nom convivial (défaut : le nom brut)

    def __post_init__(self):
        if self.display is None:
            self.display = display_name(self.kind, self.name)


def _fetch_all(c, path: str, page_size: int = 100) -> list[dict]:
    """Récupère tous les éléments d'un endpoint v4 paginé ($page/$limit)."""
    out: list[dict] = []
    page = 0
    while True:
        r = c.get(path, params={"$page": page, "$limit": page_size})
        data = r.json() or {}
        items = data.get("data") or []
        out.extend(items)
        total = (data.get("metadata") or {}).get("totalAvailableResults")
        page += 1
        if (
            not items
            or len(items) < page_size
            or (total is not None and len(out) >= total)
        ):
            break
    return out


def list_clusters(c) -> list[Entity]:
    items = _fetch_all(c, "clustermgmt/v4.0/config/clusters")
    return [
        Entity(
            kind="cluster",
            ext_id=d.get("extId"),
            name=d.get("name"),
            memory_bytes=d.get("memorySizeBytes"),
        )
        for d in items
    ]


def list_hosts(c) -> list[Entity]:
    items = _fetch_all(c, "clustermgmt/v4.0/config/hosts")
    return [
        Entity(
            kind="host",
            ext_id=d.get("extId"),
            name=d.get("hostName"),
            # PC 7.6 référence le cluster par `uuid` (parfois `extId`).
            cluster_ext_id=(
                (d.get("cluster") or {}).get("uuid")
                or (d.get("cluster") or {}).get("extId")
            ),
            memory_bytes=d.get("memorySizeBytes"),
            num_cpu_cores=d.get("numberOfCpuCores"),
            num_cpu_sockets=d.get("numberOfCpuSockets"),
        )
        for d in items
    ]


def aggregate_cluster_cpu(clusters: list[Entity], hosts: list[Entity]) -> None:
    """Renseigne sockets/cœurs de chaque cluster par somme de ses hosts.

    Le cluster n'expose pas ces totaux dans sa config ; on les calcule à
    partir des hosts qui lui sont rattachés (``cluster_ext_id == ext_id``).
    """
    for cl in clusters:
        members = [h for h in hosts if h.cluster_ext_id and h.cluster_ext_id == cl.ext_id]
        socks = [h.num_cpu_sockets for h in members if h.num_cpu_sockets]
        cores = [h.num_cpu_cores for h in members if h.num_cpu_cores]
        if socks:
            cl.num_cpu_sockets = sum(socks)
        if cores:
            cl.num_cpu_cores = sum(cores)


def list_vms(c) -> list[Entity]:
    items = _fetch_all(c, "vmm/v4.0/ahv/config/vms")
    return [
        Entity(
            kind="vm",
            ext_id=d.get("extId"),
            name=d.get("name"),
            cluster_ext_id=(
                (d.get("cluster") or {}).get("uuid")
                or (d.get("cluster") or {}).get("extId")
            ),
            memory_bytes=d.get("memorySizeBytes"),
            num_cpu_cores=d.get("numCoresPerSocket"),
            num_cpu_sockets=d.get("numSockets"),
        )
        for d in items
    ]
