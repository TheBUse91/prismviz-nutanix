"""Export de la vue affichée : Excel (.xlsx) et image (PNG).

- Vue entité -> classeur à 2 feuilles (Instantané, Historique).
- Vue agrégée -> une feuille (une ligne par entité).
- Image -> capture du widget central affiché.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .entities import Entity
from .stats import UsageSeries, bytes_to_go, format_capacity, format_pair

_HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
_HEADER_FONT = Font(bold=True, color="FFFFFF")
_LABEL_FONT = Font(bold=True)
DASH = "—"


@dataclass
class AggRow:
    name: str
    cpu_pct: float | None
    ram_pct: float | None
    ram_go_used: float | None
    ram_go_total: float | None
    storage_pct: float | None = None
    storage_used_bytes: float | None = None
    storage_total_bytes: float | None = None


def _camel_perimeter(perimeter: str) -> str:
    """« Un host » -> « UnHost », « Tous les hosts » -> « TousLesHosts »."""
    return "".join(w[:1].upper() + w[1:] for w in perimeter.split())


def _entity_slug(entity: Entity) -> str:
    """Nom convivial sans le mot de type, nettoyé pour un nom de fichier.

    « Host Windows #1 Site A - HOST-WIN-A1 » ->
    « Windows-1-Site-A-HOST-WIN-A1 ». Les VMs gardent leur nom brut.
    """
    label = entity.display or entity.name or ""
    for prefix in ("Host ", "Cluster "):
        if label.startswith(prefix):
            label = label[len(prefix):]
            break
    # Toute suite de caractères non alphanumériques -> un seul tiret.
    slug = re.sub(r"[^\w]+", "-", label, flags=re.UNICODE).strip("-")
    return slug or "export"


def export_filename(
    perimeter: str, entity: Entity | None, now: datetime, ext: str
) -> str:
    """Nom de fichier proposé : « <Périmètre>_<entité>_<date-heure><ext> ».

    Sans entité (vues agrégées) : « <Périmètre>_<date-heure><ext> ».
    """
    peri = _camel_perimeter(perimeter)
    stamp = now.strftime("%Y-%m-%d_%Hh%M")
    if entity is None:
        return f"{peri}_{stamp}{ext}"
    return f"{peri}_{_entity_slug(entity)}_{stamp}{ext}"


def _cell(v):
    return DASH if v is None else v


def _round1(v: float | None) -> float | None:
    return None if v is None else round(v, 1)


def export_entity_xlsx(
    path: str, entity: Entity, usage: UsageSeries, window: str
) -> None:
    wb = Workbook()

    inst = wb.active
    inst.title = "Instantané"
    go_used = None
    last_ts = None
    if usage.ram_bytes_used and usage.ram_bytes_used.points:
        go_used = round(bytes_to_go(usage.ram_bytes_used.last()), 1)
    if usage.cpu_pct.points:
        last_ts = usage.cpu_pct.points[-1][0].isoformat()
    go_total = round(bytes_to_go(usage.ram_total_bytes), 1) if usage.ram_total_bytes else None

    st_used = (
        usage.storage_bytes_used.last()
        if usage.storage_bytes_used and usage.storage_bytes_used.points
        else None
    )

    rows = [
        ("Entité", entity.display or entity.name),
        ("Type", entity.kind),
        ("Fenêtre", window),
        (None, None),
        ("CPU %", _cell(usage.cpu_pct.last())),
        ("RAM %", _cell(usage.ram_pct.last())),
        ("RAM (Go) utilisé", _cell(go_used)),
        ("RAM (Go) total", _cell(go_total)),
        ("Stockage %", _cell(_round1(usage.storage_pct.last()))),
        ("Stockage utilisé", format_capacity(st_used)),
        ("Stockage total", format_capacity(usage.storage_total_bytes)),
        ("Horodatage", _cell(last_ts)),
    ]
    for label, value in rows:
        inst.append([label, value])
    for r in range(1, inst.max_row + 1):
        c = inst.cell(row=r, column=1)
        if c.value:
            c.font = _LABEL_FONT
    inst.column_dimensions["A"].width = 20
    inst.column_dimensions["B"].width = 28

    hist = wb.create_sheet("Historique")
    hist.append(["Horodatage", "CPU %", "RAM %", "RAM (Go)", "Stockage %", "Stockage"])
    for c in hist[1]:
        c.font = _HEADER_FONT
        c.fill = _HEADER_FILL

    cpu = usage.cpu_pct.points
    ram = usage.ram_pct.points
    rb = usage.ram_bytes_used.points if usage.ram_bytes_used else []
    sp = usage.storage_pct.points
    sb = usage.storage_bytes_used.points if usage.storage_bytes_used else []
    for i, (ts, cpu_v) in enumerate(cpu):
        ram_v = ram[i][1] if i < len(ram) else None
        go_v = round(bytes_to_go(rb[i][1]), 1) if i < len(rb) else None
        sp_v = sp[i][1] if i < len(sp) else None
        sg_v = format_capacity(sb[i][1]) if i < len(sb) else DASH
        hist.append(
            [ts.isoformat(), _round1(cpu_v), _round1(ram_v), _cell(go_v),
             _cell(_round1(sp_v)), sg_v]
        )
    for col, w in zip("ABCDEF", (26, 10, 10, 12, 12, 16)):
        hist.column_dimensions[col].width = w

    wb.save(path)


def export_aggregate_xlsx(path: str, rows: list[AggRow]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Consommation"
    header = [
        "Nom", "CPU %", "RAM %", "RAM (Go) utilisé", "RAM (Go) total",
        "Stockage %", "Stockage utilisé", "Stockage total",
    ]
    ws.append(header)
    for c in ws[1]:
        c.font = _HEADER_FONT
        c.fill = _HEADER_FILL
    for r in rows:
        ws.append(
            [
                r.name,
                _cell(_round1(r.cpu_pct)),
                _cell(_round1(r.ram_pct)),
                _cell(_round1(r.ram_go_used)),
                _cell(_round1(r.ram_go_total)),
                _cell(_round1(r.storage_pct)),
                format_capacity(r.storage_used_bytes),
                format_capacity(r.storage_total_bytes),
            ]
        )
    for col, w in zip("ABCDEFGH", (28, 10, 10, 18, 16, 12, 16, 14)):
        ws.column_dimensions[col].width = w
    wb.save(path)


def export_widget_png(widget, path: str) -> None:
    """Capture le widget affiché en PNG (ce que voit l'utilisateur)."""
    widget.grab().save(path, "PNG")
