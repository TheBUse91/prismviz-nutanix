"""Tests for the circular gauge widget."""
from prismviz.ui.gauges import Gauge


def test_gauge_sets_and_formats(qapp):
    g = Gauge()
    g.set_value(68.0, "CPU")
    assert g.value_text() == "68%"
    assert g.caption_text() == "CPU"


def test_gauge_none_shows_dash(qapp):
    g = Gauge()
    g.set_value(None)
    assert g.value_text() == "—"


def test_gauge_color_thresholds(qapp):
    g = Gauge()
    g.set_value(50.0)
    assert g.zone() == "ok"
    g.set_value(78.0)
    assert g.zone() == "warn"
    g.set_value(92.0)
    assert g.zone() == "crit"
    g.set_value(None)
    assert g.zone() == "none"
