"""Point d'entrée de PrismViz.

Affiche le dialogue de connexion, se connecte à Prism Central, charge les
listes d'entités, puis ouvre la fenêtre principale. Les erreurs de connexion
sont montrées en français et renvoient au dialogue.
"""
from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from .entities import list_clusters, list_hosts, list_vms
from .prism_client import AuthError, PrismClient, PrismError, TLSError, UnreachableError
from .ui.connect_dialog import ConnectDialog
from .ui.main_window import MainWindow

_DARK = """
QWidget { background:#0f1115; color:#e5e9f0; font-size:13px; }
QComboBox, QLineEdit, QPushButton { background:#222633; border:1px solid #2e3444;
    border-radius:6px; padding:5px 9px; }
QPushButton:checked { background:#3b82f6; border-color:#3b82f6; color:white; }
QHeaderView::section { background:#161922; color:#c9d1e0; border:0; padding:6px; }
QTableView { background:#161922; gridline-color:#2e3444; selection-background-color:#2a3550; }
"""


def _error_text(exc: PrismError) -> str:
    if isinstance(exc, AuthError):
        return "Identifiants refusés. Vérifiez l'utilisateur et le mot de passe."
    if isinstance(exc, TLSError):
        return str(exc)
    if isinstance(exc, UnreachableError):
        return "Prism Central est injoignable. Vérifiez l'adresse et le réseau."
    return f"Erreur de connexion : {exc}"


def _connect_and_load(vals: dict):
    """Returns (client, clusters, hosts, vms) or raises PrismError."""
    verify = not vals["insecure"]
    if vals["insecure"]:
        import urllib3

        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    client = PrismClient(vals["host"], vals["port"], vals["user"], vals["password"], verify)
    client.check_login()
    return client, list_clusters(client), list_hosts(client), list_vms(client)


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(_DARK)

    while True:
        dlg = ConnectDialog()
        if dlg.exec() != QDialog.Accepted:
            return 0
        vals = dlg.values()
        if not vals["host"]:
            QMessageBox.warning(None, "Connexion", "Veuillez saisir l'adresse de Prism Central.")
            continue
        app.setOverrideCursor(Qt.WaitCursor)
        try:
            client, clusters, hosts, vms = _connect_and_load(vals)
        except PrismError as exc:
            app.restoreOverrideCursor()
            QMessageBox.critical(None, "Connexion", _error_text(exc))
            continue
        except Exception as exc:  # noqa: BLE001 — surface anything unexpected
            app.restoreOverrideCursor()
            QMessageBox.critical(None, "Connexion", f"Erreur inattendue : {exc}")
            continue
        app.restoreOverrideCursor()
        break

    win = MainWindow()
    win.populate_entities(clusters, hosts, vms)
    win.set_perimeter("Un host")
    win.set_client(client)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
