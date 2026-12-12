"""Tests for the sortable aggregate table (option C)."""
from prismviz.export import AggRow
from prismviz.ui.table_view import TableView

GIB = 1024 ** 3


def _rows():
    return [
        AggRow("node-02", 40.0, 63.0, 80.0, 128.0),
        AggRow("node-03", 81.0, 81.0, 204.0, 256.0),
        AggRow("node-01", 100.0, 55.0, 70.0, 128.0),
    ]


def test_table_populates(qapp):
    t = TableView()
    t.set_rows(_rows())
    assert t.row_count() == 3


def test_table_sorts_cpu_desc_numerically(qapp):
    t = TableView()
    t.set_rows(_rows())
    t.sort_by_cpu_desc()
    # 100 must come before 81 and 40 (numeric, not string sort)
    assert t.first_row_name() == "node-01"


def test_table_none_values_dont_crash(qapp):
    t = TableView()
    t.set_rows([AggRow("node-x", None, None, None, 128.0)])
    assert t.row_count() == 1
    t.sort_by_cpu_desc()
    assert t.first_row_name() == "node-x"


def test_table_has_storage_columns(qapp):
    t = TableView()
    headers = [
        t._model.horizontalHeaderItem(i).text()
        for i in range(t._model.columnCount())
    ]
    assert "Stockage %" in headers
    assert "Stockage" in headers


def test_table_storage_values(qapp):
    t = TableView()
    t.set_rows([AggRow("c", 10.0, 50.0, 500.0, 1000.0, 25.0, 500 * GIB, 2000 * GIB)])
    assert t.row_count() == 1
