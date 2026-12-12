"""Tests for PrismClient — connection to Prism Central (reused from prismtool)."""
import pytest
import requests

from prismviz.prism_client import (
    PrismClient,
    AuthError,
    ApiError,
    TLSError,
    UnreachableError,
)


class FakeResponse:
    def __init__(self, status_code=200, text="", json_data=None):
        self.status_code = status_code
        self.text = text
        self._json = json_data or {}

    def json(self):
        return self._json


class FakeSession:
    """Records the last request and returns a canned response (or raises)."""

    def __init__(self, response=None, raise_exc=None):
        self.auth = None
        self.headers = {}
        self.response = response or FakeResponse()
        self.raise_exc = raise_exc
        self.calls = []

    def request(self, method, url, **kw):
        self.calls.append({"method": method, "url": url, **kw})
        if self.raise_exc is not None:
            raise self.raise_exc
        return self.response


def test_base_url_and_auth():
    c = PrismClient("pc.local", 9440, "admin", "pw", verify=False)
    assert c.base == "https://pc.local:9440/api"
    assert c.s.auth == ("admin", "pw")
    assert c.verify is False


def test_get_builds_url_and_passes_verify():
    c = PrismClient("pc.local", 9440, "admin", "pw", verify=False, timeout=42)
    c.s = FakeSession(FakeResponse(200))
    c.get("clustermgmt/v4.0/config/clusters", params={"$limit": 1})
    call = c.s.calls[-1]
    assert call["method"] == "GET"
    assert call["url"] == "https://pc.local:9440/api/clustermgmt/v4.0/config/clusters"
    assert call["verify"] is False
    assert call["timeout"] == 42
    assert call["params"] == {"$limit": 1}


def test_check_login_raises_autherror_on_401():
    c = PrismClient("pc.local", 9440, "admin", "bad", verify=False)
    c.s = FakeSession(FakeResponse(401, text="unauthorized"))
    with pytest.raises(AuthError):
        c.check_login()


def test_check_login_ok_on_200():
    c = PrismClient("pc.local", 9440, "admin", "pw", verify=False)
    c.s = FakeSession(FakeResponse(200, json_data={"status": {"name": "admin"}}))
    c.check_login()  # no exception


def test_check_login_other_error_raises_apierror():
    c = PrismClient("pc.local", 9440, "admin", "pw", verify=False)
    c.s = FakeSession(FakeResponse(500, text="boom"))
    with pytest.raises(ApiError):
        c.check_login()


def test_tls_error_mapped():
    c = PrismClient("pc.local", 9440, "admin", "pw", verify=True)
    c.s = FakeSession(raise_exc=requests.exceptions.SSLError("cert"))
    with pytest.raises(TLSError):
        c.get("nutanix/v3/users/me")


def test_connection_error_mapped():
    c = PrismClient("pc.local", 9440, "admin", "pw", verify=False)
    c.s = FakeSession(raise_exc=requests.exceptions.ConnectionError("down"))
    with pytest.raises(UnreachableError):
        c.get("nutanix/v3/users/me")
