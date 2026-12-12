"""Diagnostic PrismViz : capture les RÉPONSES BRUTES de l'API stats/config.

But : voir exactement ce que renvoie votre Prism Central 7.6 pour pouvoir
corriger les noms de métriques et les chemins d'endpoints dans stats.py.

AUCUN mot de passe n'est écrit dans le fichier de sortie.
Le fichier produit : C:\\Users\\utilisateur\\prismviz_diag.txt
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone

from PySide6.QtWidgets import QApplication, QMessageBox

from prismviz.prism_client import PrismClient
from prismviz.ui.connect_dialog import ConnectDialog
from prismviz import entities as ent

OUT_PATH = os.path.join(os.path.expanduser("~"), "prismviz_diag.txt")
MAXLEN = 20000  # tronque chaque corps de réponse pour garder le fichier lisible

lines: list[str] = []


def log(s: str = "") -> None:
    lines.append(s)


def dump_response(title: str, r) -> None:
    log("=" * 78)
    log(title)
    log(f"URL    : {getattr(r, 'url', '?')}")
    log(f"STATUS : {getattr(r, 'status_code', '?')}")
    body = getattr(r, "text", "") or ""
    # On reformate le JSON si possible pour la lisibilité.
    try:
        body = json.dumps(r.json(), indent=2, ensure_ascii=False, default=str)
    except Exception:
        pass
    log(body[:MAXLEN])
    if len(body) > MAXLEN:
        log(f"... [tronqué, {len(body)} caractères au total]")
    log("")


def main() -> int:
    app = QApplication(sys.argv)
    dlg = ConnectDialog()
    if not dlg.exec():
        return 0
    v = dlg.values()
    c = PrismClient(
        v["host"], int(v["port"]), v["user"], v["password"],
        verify=not v["insecure"],
    )

    log(f"Diagnostic PrismViz — {datetime.now().isoformat()}")
    log(f"Host : {v['host']}:{v['port']}  (certificat ignoré : {v['insecure']})")
    log("")

    # 1) Contrôle de connexion
    try:
        c.check_login()
        log("check_login : OK")
    except Exception as e:
        log(f"check_login : {type(e).__name__}: {e}")
    log("")

    # 2) Un exemplaire BRUT de chaque type d'entité (pour voir les noms de champs
    #    mémoire/cpu dans la config).
    for label, path in [
        ("CONFIG CLUSTER (1er élément brut)", "clustermgmt/v4.0/config/clusters"),
        ("CONFIG HOST (1er élément brut)", "clustermgmt/v4.0/config/hosts"),
        ("CONFIG VM (1er élément brut)", "vmm/v4.0/ahv/config/vms"),
    ]:
        try:
            r = c.get(path, params={"$page": 0, "$limit": 1})
            log("=" * 78)
            log(label)
            log(f"URL    : {r.url}")
            log(f"STATUS : {r.status_code}")
            data = (r.json() or {}).get("data") or []
            first = data[0] if data else {}
            log(json.dumps(first, indent=2, ensure_ascii=False, default=str)[:MAXLEN])
            log("")
        except Exception as e:
            log(f"{label} : {type(e).__name__}: {e}")
            log("")

    # 3) On prend la 1re entité réelle de chaque type et on tape ses stats.
    try:
        clusters = ent.list_clusters(c)
    except Exception as e:
        clusters = []
        log(f"list_clusters : {type(e).__name__}: {e}")
    try:
        hosts = ent.list_hosts(c)
    except Exception as e:
        hosts = []
        log(f"list_hosts : {type(e).__name__}: {e}")
    try:
        vms = ent.list_vms(c)
    except Exception as e:
        vms = []
        log(f"list_vms : {type(e).__name__}: {e}")

    cluster = clusters[0] if clusters else None
    host = hosts[0] if hosts else None
    vm = vms[0] if vms else None

    log("=" * 78)
    log(f"Entités choisies pour le test stats :")
    log(f"  cluster : {getattr(cluster, 'name', None)}  extId={getattr(cluster, 'ext_id', None)}")
    log(f"  host    : {getattr(host, 'name', None)}  extId={getattr(host, 'ext_id', None)}  cluster_extId={getattr(host, 'cluster_ext_id', None)}")
    log(f"  vm      : {getattr(vm, 'name', None)}  extId={getattr(vm, 'ext_id', None)}")
    log("")

    now = datetime.now(timezone.utc)
    start = (now - timedelta(hours=1)).isoformat()
    end = now.isoformat()
    params = {
        "$startTime": start,
        "$endTime": end,
        "$samplingInterval": 60,
        "$statType": "AVG",
    }

    # Chemins candidats à tester (le 1er est celui utilisé actuellement).
    candidates: list[tuple[str, str]] = []
    if cluster:
        candidates.append((
            "STATS CLUSTER (actuel)",
            f"clustermgmt/v4.0/stats/clusters/{cluster.ext_id}",
        ))
    if host:
        candidates.append((
            "STATS HOST (actuel — imbriqué)",
            f"clustermgmt/v4.0/stats/clusters/{host.cluster_ext_id}/hosts/{host.ext_id}",
        ))
        candidates.append((
            "STATS HOST (variante — non imbriqué)",
            f"clustermgmt/v4.0/stats/hosts/{host.ext_id}",
        ))
    if vm:
        candidates.append((
            "STATS VM (actuel)",
            f"vmm/v4.0/ahv/stats/vms/{vm.ext_id}",
        ))
        candidates.append((
            "STATS VM (variante sans ahv)",
            f"vmm/v4.0/stats/vms/{vm.ext_id}",
        ))

    for title, path in candidates:
        try:
            r = c.get(path, params=params)
            dump_response(title, r)
        except Exception as e:
            log("=" * 78)
            log(title)
            log(f"EXCEPTION : {type(e).__name__}: {e}")
            log("")

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    QMessageBox.information(
        None,
        "Diagnostic terminé",
        f"Fichier écrit :\n{OUT_PATH}\n\nEnvoyez ce fichier à Claude.",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
