"""Tests for Excel export (PNG export covered by the Task 11 smoke test)."""
from datetime import datetime, timezone

import openpyxl

from prismviz.entities import Entity
from prismviz.stats import Series, UsageSeries
from prismviz.export import (
    AggRow,
    export_entity_xlsx,
    export_aggregate_xlsx,
    export_filename,
)

T = datetime(2026, 12, 11, 10, 0, 0, tzinfo=timezone.utc)
GIB = 1024 ** 3


def test_export_filename_vm_keeps_raw_name():
    e = Entity("vm", "V1", "web-01")
    now = datetime(2026, 12, 12, 18, 28)
    assert export_filename("Une VM", e, now, ".png") == \
        "UneVM_web-01_2026-12-12_18h28.png"


def test_export_filename_host_uses_friendly_slug():
    e = Entity("host", "H1", "HOST-WIN-A1")  # display auto = nom convivial
    now = datetime(2026, 12, 12, 18, 28)
    assert export_filename("Un host", e, now, ".xlsx") == \
        "UnHost_Windows-1-Site-A-HOST-WIN-A1_2026-12-12_18h28.xlsx"


def test_export_filename_cluster_strips_type_word():
    e = Entity("cluster", "CL1", "CLUSTER-LNX-A")
    now = datetime(2026, 12, 12, 9, 5)
    assert export_filename("Un cluster", e, now, ".png") == \
        "UnCluster_Linux-Site-A-CLUSTER-LNX-A_2026-12-12_09h05.png"


def test_export_filename_aggregate_has_no_entity():
    now = datetime(2026, 12, 12, 18, 28)
    assert export_filename("Tous les hosts", None, now, ".xlsx") == \
        "TousLesHosts_2026-12-12_18h28.xlsx"


def _usage():
    return UsageSeries(
        cpu_pct=Series([(T, 68.0)]),
        ram_pct=Series([(T, 81.0)]),
        ram_bytes_used=Series([(T, 204 * GIB)]),
        ram_total_bytes=256 * GIB,
    )


def test_entity_xlsx_has_two_sheets_and_values(tmp_path):
    p = tmp_path / "entity.xlsx"
    entity = Entity("host", "H1", "NTNX-node-03", cluster_ext_id="CL1", memory_bytes=256 * GIB)
    export_entity_xlsx(str(p), entity, _usage(), "24h")

    wb = openpyxl.load_workbook(p)
    assert wb.sheetnames == ["Instantané", "Historique"]

    inst = wb["Instantané"]
    flat = {row[0]: row[1] for row in inst.iter_rows(values_only=True) if row[0]}
    assert flat["Entité"] == "NTNX-node-03"
    assert flat["CPU %"] == 68.0
    assert flat["RAM %"] == 81.0

    hist = wb["Historique"]
    header = [c.value for c in hist[1]]
    assert header == ["Horodatage", "CPU %", "RAM %", "RAM (Go)", "Stockage %", "Stockage"]
    assert hist.max_row == 2  # header + one sample


def test_aggregate_xlsx_rows(tmp_path):
    p = tmp_path / "agg.xlsx"
    rows = [
        AggRow("node-03", 81.0, 81.0, 204.0, 256.0),
        AggRow("node-04", None, None, None, 128.0),
    ]
    export_aggregate_xlsx(str(p), rows)

    wb = openpyxl.load_workbook(p)
    ws = wb.active
    header = [c.value for c in ws[1]]
    assert header == [
        "Nom", "CPU %", "RAM %", "RAM (Go) utilisé", "RAM (Go) total",
        "Stockage %", "Stockage utilisé", "Stockage total",
    ]
    assert ws.max_row == 3  # header + 2 rows
    assert ws.cell(row=2, column=1).value == "node-03"
    assert ws.cell(row=3, column=2).value == "—"  # None CPU rendered as dash
