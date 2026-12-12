"""Dialogue de connexion à Prism Central (reprend l'UX de prismtool)."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QVBoxLayout,
)


class ConnectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connexion à Prism Central")
        self.setMinimumWidth(360)

        self.host_edit = QLineEdit()
        self.host_edit.setPlaceholderText("FQDN ou IP")
        self.port_edit = QLineEdit("9440")
        self.user_edit = QLineEdit("admin")
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.insecure_check = QCheckBox(
            "Ignorer la vérification du certificat (auto-signé)"
        )
        self.insecure_check.setChecked(True)

        form = QFormLayout()
        form.addRow("Adresse", self.host_edit)
        form.addRow("Port", self.port_edit)
        form.addRow("Utilisateur", self.user_edit)
        form.addRow("Mot de passe", self.password_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.button(QDialogButtonBox.Ok).setText("Se connecter")
        buttons.button(QDialogButtonBox.Cancel).setText("Annuler")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.insecure_check)
        layout.addWidget(buttons)

    def values(self) -> dict:
        try:
            port = int(self.port_edit.text().strip() or "9440")
        except ValueError:
            port = 9440
        return {
            "host": self.host_edit.text().strip(),
            "port": port,
            "user": self.user_edit.text().strip() or "admin",
            "password": self.password_edit.text(),
            "insecure": self.insecure_check.isChecked(),
        }
