"""End-to-end smoke test: the app builds its window and can export an image."""
import importlib

from prismviz.entities import Entity
from prismviz.export import export_widget_png
from prismviz.ui.main_window import MainWindow

GIB = 1024 ** 3


def test_entry_point_exposes_main(qapp):
    main_mod = importlib.import_module("main")
    assert callable(main_mod.main)


def test_window_builds_and_png_export(qapp, tmp_path):
    w = MainWindow()
    w.populate_entities(
        [Entity("cluster", "CL1", "PROD-01")],
        [Entity("host", "H1", "node-1", cluster_ext_id="CL1", memory_bytes=256 * GIB)],
        [Entity("vm", "V1", "web-01", cluster_ext_id="CL1", memory_bytes=8 * GIB)],
    )
    w.set_perimeter("Tous les hosts")
    w.resize(600, 400)
    w.show()
    qapp.processEvents()

    out = tmp_path / "shot.png"
    export_widget_png(w.current_export_widget(), str(out))
    assert out.exists()
    assert out.stat().st_size > 0
