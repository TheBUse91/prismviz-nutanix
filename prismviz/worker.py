"""Appels réseau hors du thread UI, et agrégation « tous les hosts/clusters ».

``Worker.run_task`` exécute une fonction sur un QThread et émet ``done`` /
``failed`` ; l'interface reste réactive. ``fetch_aggregate`` récupère le dernier
point de stats de chaque entité (en tolérant les indisponibilités) pour le
tableau de la vue agrégée.
"""
from __future__ import annotations

import time
from typing import Any, Callable

from PySide6.QtCore import QObject, QThread, Signal

from .entities import Entity
from .export import AggRow
from .stats import fetch_entity_usage, bytes_to_go, StatsUnavailable

# Sur un Prism Central chargé, l'appel de stats d'un host échoue parfois de
# façon transitoire (throttling, 5xx, série vide) — et ce ne sont jamais les
# mêmes hosts d'un rafraîchissement à l'autre. On réessaie quelques fois.
_AGG_RETRY_ATTEMPTS = 3
_AGG_RETRY_SLEEP = 0.4  # secondes entre deux tentatives


def _agg_row(entity: Entity, usage) -> AggRow:
    if entity.memory_bytes:
        go_total = bytes_to_go(entity.memory_bytes)
    elif usage is not None and usage.ram_total_bytes:
        go_total = bytes_to_go(usage.ram_total_bytes)
    else:
        go_total = None

    cpu = usage.cpu_pct.last() if usage else None
    ram = usage.ram_pct.last() if usage else None

    if usage and usage.ram_bytes_used and usage.ram_bytes_used.last() is not None:
        go_used = bytes_to_go(usage.ram_bytes_used.last())
    elif ram is not None and go_total is not None:
        go_used = ram / 100.0 * go_total
    else:
        go_used = None

    st_pct = usage.storage_pct.last() if usage else None
    st_used = (
        usage.storage_bytes_used.last()
        if usage and usage.storage_bytes_used and usage.storage_bytes_used.points
        else None
    )
    st_total = usage.storage_total_bytes if usage else None

    name = entity.display or entity.name
    return AggRow(name, cpu, ram, go_used, go_total, st_pct, st_used, st_total)


def _usage_is_empty(usage) -> bool:
    """Vrai si aucune donnée exploitable (probable échec transitoire)."""
    if usage is None:
        return True
    return not usage.cpu_pct.points and not usage.ram_pct.points


def _fetch_one_with_retry(c, e: Entity, window: str):
    """Récupère l'usage d'une entité en réessayant les échecs transitoires.

    Une indisponibilité réelle (404/403 -> StatsUnavailable) n'est pas
    réessayée ; une erreur réseau ou une série vide l'est.
    """
    usage = None
    for attempt in range(_AGG_RETRY_ATTEMPTS):
        try:
            usage = fetch_entity_usage(c, e, window)
        except StatsUnavailable:
            return None  # réellement indisponible : inutile d'insister
        except Exception:
            usage = None  # transitoire (réseau, 5xx) : on réessaie
        if not _usage_is_empty(usage):
            return usage
        if attempt + 1 < _AGG_RETRY_ATTEMPTS:
            time.sleep(_AGG_RETRY_SLEEP)
    return usage


def fetch_aggregate(c, entities: list[Entity], window: str) -> list[AggRow]:
    rows: list[AggRow] = []
    for e in entities:
        usage = _fetch_one_with_retry(c, e, window)
        rows.append(_agg_row(e, usage))
    return rows


class _Job(QObject):
    done = Signal(object)
    failed = Signal(object)

    def __init__(self, fn: Callable[[], Any]):
        super().__init__()
        self.fn = fn

    def run(self) -> None:
        try:
            result = self.fn()
        except Exception as e:  # report to the UI thread
            self.failed.emit(e)
        else:
            self.done.emit(result)


class Worker(QObject):
    """Runs a callable on a background QThread; emits done/failed on the UI thread."""

    done = Signal(object)
    failed = Signal(object)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._active: list[tuple[QThread, _Job]] = []

    def run_task(self, fn: Callable[[], Any]) -> None:
        thread = QThread()
        job = _Job(fn)
        job.moveToThread(thread)
        thread.started.connect(job.run)
        job.done.connect(self.done)
        job.failed.connect(self.failed)
        job.done.connect(thread.quit)
        job.failed.connect(thread.quit)
        pair = (thread, job)
        self._active.append(pair)

        def _cleanup():
            if pair in self._active:
                self._active.remove(pair)
            job.deleteLater()
            thread.deleteLater()

        thread.finished.connect(_cleanup)
        thread.start()
