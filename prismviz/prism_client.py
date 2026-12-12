"""Connexion à Nutanix Prism Central.

Reprend la brique de connexion de ``prismtool`` (requests.Session, auth
basique, certificat vérifiable ou ignoré) et expose des helpers GET/POST sur
``https://<host>:<port>/api``.
"""
from __future__ import annotations

import requests


class PrismError(Exception):
    """Erreur générique de communication avec Prism Central."""


class AuthError(PrismError):
    """Identifiants refusés (HTTP 401)."""


class ApiError(PrismError):
    """Réponse d'erreur inattendue de l'API."""


class TLSError(PrismError):
    """Échec de vérification du certificat TLS."""


class UnreachableError(PrismError):
    """Prism Central injoignable (erreur réseau)."""


class PrismClient:
    def __init__(
        self,
        host: str,
        port: int,
        user: str,
        password: str,
        verify: bool | str,
        timeout: int = 60,
    ):
        self.base = f"https://{host}:{port}/api"
        self.verify = verify
        self.timeout = timeout
        self.s = requests.Session()
        self.s.auth = (user, password)
        self.s.headers.update(
            {"Accept": "application/json", "Content-Type": "application/json"}
        )

    def _request(self, method: str, path: str, **kw) -> requests.Response:
        url = f"{self.base}/{path.lstrip('/')}"
        try:
            return self.s.request(
                method, url, timeout=self.timeout, verify=self.verify, **kw
            )
        except requests.exceptions.SSLError as e:
            raise TLSError(
                "Erreur de certificat TLS. Le certificat est probablement "
                "auto-signé : cochez « Ignorer le certificat »."
            ) from e
        except requests.exceptions.ConnectionError as e:
            raise UnreachableError(f"Prism Central injoignable : {e}") from e

    def get(self, path: str, params: dict | None = None) -> requests.Response:
        return self._request("GET", path, params=params)

    def post(self, path: str, json: dict) -> requests.Response:
        return self._request("POST", path, json=json)

    def check_login(self) -> None:
        """Vérifie les identifiants via un endpoint présent sur toute PC."""
        r = self.get("nutanix/v3/users/me")
        if r.status_code == 401:
            raise AuthError("Identifiants refusés (HTTP 401).")
        if r.status_code >= 400 and r.status_code != 404:
            raise ApiError(
                f"Échec du contrôle de connexion : HTTP {r.status_code} "
                f"{(r.text or '')[:200]}"
            )
