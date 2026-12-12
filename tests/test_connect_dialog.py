"""Tests for the French connection dialog."""
from prismviz.ui.connect_dialog import ConnectDialog


def test_connect_dialog_defaults_and_values(qapp):
    d = ConnectDialog()
    d.host_edit.setText("pc.local")
    d.password_edit.setText("secret")
    v = d.values()
    assert v["host"] == "pc.local"
    assert v["port"] == 9440
    assert v["user"] == "admin"
    assert v["password"] == "secret"
    assert v["insecure"] is True


def test_connect_dialog_port_is_int_and_editable(qapp):
    d = ConnectDialog()
    d.port_edit.setText("9441")
    assert d.values()["port"] == 9441


def test_password_field_is_masked(qapp):
    from PySide6.QtWidgets import QLineEdit

    d = ConnectDialog()
    assert d.password_edit.echoMode() == QLineEdit.Password
