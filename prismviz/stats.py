"""Récupération et normalisation des stats CPU/RAM (API v4).

Couche volontairement tolérante : la forme exacte des réponses v4 (noms de
champs host/cluster, enveloppe) n'est confirmée qu'en partie. ``extract_series``
cherche chaque métrique au niveau de ``data`` ou sous ``data["stats"]``, et
``fetch_entity_usage`` essaie plusieurs noms candidats. Un endpoint absent lève
``StatsUnavailable`` plutôt que d'afficher des courbes vides.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from .entities import Entity
from .prism_client import PrismError

# Label de fenêtre -> (durée en secondes, intervalle d'échantillonnage en s).
# Ordre croissant : les boutons de l'UI suivent cet ordre d'insertion.
WINDOWS: dict[str, tuple[int, int]] = {
    "5m": (300, 60),
    "15m": (900, 60),
    "30m": (1800, 60),
    "45m": (2700, 60),
    "1h": (3600, 60),
    "2h": (7200, 60),
    "6h": (21600, 300),
    "12h": (43200, 300),
    "24h": (86400, 900),
    "7j": (604800, 3600),
    "14j": (1209600, 7200),
    "30j": (2592000, 21600),
    "60j": (5184000, 43200),
    "120j": (10368000, 86400),
    "240j": (20736000, 172800),
    "1a": (31536000, 259200),
}

# Noms de métriques confirmés sur Prism Central 7.6 (API v4), par ordre de
# préférence. L'ordre importe : extract_series prend la 1re clé présente.
CPU_KEYS = ["hypervisorCpuUsagePpm", "cpuUsagePpm"]
RAM_PCT_KEYS = [
    "aggregateHypervisorMemoryUsagePpm",  # cluster + host (dense, aligné Prism)
    "memoryUsagePpm",                      # VM
    "overallMemoryUsagePpm",
    "reportedMemoryUsagePpm",
    "guestMemoryUsagePpm",
    "hypervisorMemoryUsagePpm",
]
# Capacité mémoire totale (quand la config ne la porte pas, ex. cluster).
RAM_TOTAL_BYTES_KEYS = ["memoryCapacityBytes"]
# Pour une VM, le total mémoire est porté par les tuples de stats eux-mêmes.
VM_RAM_TOTAL_BYTES_KEYS = ["configuredMemoryBytes", "physicalMemoryAllocatedBytes"]

# Stockage (clusters + hosts ; absent des VMs).
STORAGE_USED_BYTES_KEYS = ["storageUsageBytes"]
STORAGE_TOTAL_BYTES_KEYS = ["storageCapacityBytes"]

# L'endpoint stats VM exige $select ; seul "stats" ramène les tuples AVEC
# leur horodatage (les sélections par métrique renvoient 200 mais sans
# timestamp, donc aucune série exploitable). Confirmé sur PC 7.6.
VM_SELECT = "stats"


class StatsUnavailable(PrismError):
    """L'endpoint de stats n'est pas disponible pour cette entité (404/403)."""


@dataclass
class Series:
    points: list[tuple[datetime, float]] = field(default_factory=list)

    def last(self) -> float | None:
        return self.points[-1][1] if self.points else None


@dataclass
class UsageSeries:
    cpu_pct: Series
    ram_pct: Series
    ram_bytes_used: Series | None
    ram_total_bytes: int | None
    storage_pct: Series = field(default_factory=Series)
    storage_bytes_used: Series | None = None
    storage_total_bytes: int | None = None


def ppm_to_pct(ppm: float) -> float:
    return ppm / 10000.0


def bytes_to_go(n: float) -> float:
    return n / 1024 ** 3


def bytes_to_to(n: float) -> float:
    return n / 1024 ** 4


def format_capacity(n: float | None) -> str:
    """Formate une quantité d'octets, unité automatique (Go sous 1 To, sinon To)."""
    if n is None:
        return "—"
    go = n / 1024 ** 3
    if go >= 1024:
        return f"{go / 1024:.1f} To".replace(".", ",")
    return f"{round(go)} Go"


def format_pair(used: float | None, total: float | None) -> str:
    """« utilisé / total » avec unité automatique ; « — » si tout est absent."""
    if used is None and total is None:
        return "—"
    return f"{format_capacity(used)} / {format_capacity(total)}"


def format_cpu_topology(sockets: int | None, cores: int | None) -> str:
    """« N sockets · M cœurs » ; n'affiche que les parties connues, sinon ''."""
    parts = []
    if sockets:
        parts.append(f"{sockets} socket" + ("s" if sockets > 1 else ""))
    if cores:
        parts.append(f"{cores} cœur" + ("s" if cores > 1 else ""))
    return " · ".join(parts)


def format_vcpu(sockets: int | None, cores: int | None) -> str:
    """« N vCPU » pour une VM (N = sockets × cœurs/socket) ; '' si inconnu."""
    if not sockets or not cores:
        return ""
    return f"{sockets * cores} vCPU"


def _parse_ts(s: str) -> datetime:
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    return datetime.fromisoformat(s)


def extract_series(resp: dict, candidate_keys: list[str]) -> Series:
    """Première clé candidate présente dans ``data`` ou ``data['stats']``."""
    container = (resp or {}).get("data") or {}
    if not isinstance(container, dict):
        return Series()
    sources = [container, container.get("stats") or {}]
    for key in candidate_keys:
        for src in sources:
            raw = src.get(key) if isinstance(src, dict) else None
            if isinstance(raw, list) and raw:
                points = []
                for item in raw:
                    val = item.get("value")
                    ts = item.get("timestamp")
                    if val is None or ts is None:
                        continue
                    points.append((_parse_ts(ts), float(val)))
                # L'API renvoie du plus récent au plus ancien : on trie
                # par ordre chronologique pour la courbe et pour .last().
                points.sort(key=lambda p: p[0])
                return Series(points)
    return Series()


def extract_vm_series(resp: dict, candidate_keys: list[str]) -> Series:
    """Série pour une VM : ``data['stats']`` est une LISTE de tuples horodatés
    (chaque métrique est une clé directe du tuple), contrairement aux
    clusters/hosts où chaque métrique est elle-même une liste de points.

    Les tuples sans la métrique ou sans horodatage (métadonnées) sont ignorés.
    """
    container = (resp or {}).get("data") or {}
    tuples = container.get("stats") if isinstance(container, dict) else None
    if not isinstance(tuples, list):
        return Series()
    for key in candidate_keys:
        points = []
        for item in tuples:
            if not isinstance(item, dict):
                continue
            val = item.get(key)
            ts = item.get("timestamp")
            if val is None or ts is None:
                continue
            points.append((_parse_ts(ts), float(val)))
        if points:
            points.sort(key=lambda p: p[0])
            return Series(points)
    return Series()


def _convert(series: Series, fn) -> Series:
    return Series([(t, fn(v)) for t, v in series.points])


def time_range(window: str, now: datetime) -> tuple[str, str]:
    span = WINDOWS[window][0]
    start = now - timedelta(seconds=span)
    return start.isoformat(), now.isoformat()


def _stats_path(entity: Entity) -> str:
    if entity.kind == "cluster":
        return f"clustermgmt/v4.0/stats/clusters/{entity.ext_id}"
    if entity.kind == "host":
        return (
            f"clustermgmt/v4.0/stats/clusters/{entity.cluster_ext_id}"
            f"/hosts/{entity.ext_id}"
        )
    if entity.kind == "vm":
        return f"vmm/v4.0/ahv/stats/vms/{entity.ext_id}"
    raise ValueError(f"type d'entité inconnu : {entity.kind}")


def fetch_entity_usage(
    c, entity: Entity, window: str, now: datetime | None = None
) -> UsageSeries:
    now = now or datetime.now(timezone.utc)
    interval = WINDOWS[window][1]
    start, end = time_range(window, now)
    params = {
        "$startTime": start,
        "$endTime": end,
        "$samplingInterval": interval,
        "$statType": "AVG",
    }
    is_vm = entity.kind == "vm"
    if is_vm:
        params["$select"] = VM_SELECT
    r = c.get(_stats_path(entity), params=params)
    if getattr(r, "status_code", 200) in (403, 404):
        raise StatsUnavailable(
            f"Stats indisponibles pour {entity.kind} {entity.name} "
            f"(HTTP {r.status_code})."
        )
    data = r.json()

    # Les VMs renvoient une liste de tuples ; clusters/hosts, une liste par
    # métrique. On choisit l'extracteur et les clés « total » en conséquence.
    extract = extract_vm_series if is_vm else extract_series
    ram_total_keys = VM_RAM_TOTAL_BYTES_KEYS if is_vm else RAM_TOTAL_BYTES_KEYS

    cpu_pct = _convert(extract(data, CPU_KEYS), ppm_to_pct)
    ram_pct = _convert(extract(data, RAM_PCT_KEYS), ppm_to_pct)

    # Total RAM : d'abord les stats (capacité/config), sinon la config entité.
    total_series = extract(data, ram_total_keys)
    total_last = total_series.last()
    total_bytes = int(total_last) if total_last is not None else entity.memory_bytes

    # RAM utilisée (octets) DÉRIVÉE de RAM % × total, pour que la jauge % et
    # la valeur en Go racontent toujours la même histoire.
    if total_bytes and ram_pct.points:
        ram_bytes_used = Series(
            [(t, pct / 100.0 * total_bytes) for t, pct in ram_pct.points]
        )
    else:
        ram_bytes_used = None

    # Stockage : clusters/hosts uniquement (absent des VMs).
    if is_vm:
        storage_pct = Series()
        storage_bytes_used = None
        storage_total_bytes = None
    else:
        st_used = extract_series(data, STORAGE_USED_BYTES_KEYS)
        st_total_series = extract_series(data, STORAGE_TOTAL_BYTES_KEYS)
        st_total_last = st_total_series.last()
        storage_total_bytes = (
            int(st_total_last) if st_total_last is not None else None
        )
        if st_used.points and storage_total_bytes:
            storage_pct = Series(
                [(t, v / storage_total_bytes * 100.0) for t, v in st_used.points]
            )
            storage_bytes_used = st_used
        else:
            storage_pct = Series()
            storage_bytes_used = st_used if st_used.points else None

    return UsageSeries(
        cpu_pct,
        ram_pct,
        ram_bytes_used,
        total_bytes,
        storage_pct,
        storage_bytes_used,
        storage_total_bytes,
    )
