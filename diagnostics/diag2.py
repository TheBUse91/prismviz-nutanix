"""Diagnostic PrismViz #2 : liste les NOMS de métriques stats (compact).

Applique déjà les corrections déduites du 1er diagnostic :
  - host : cluster référencé par ``cluster.uuid`` (et non extId)
  - vm   : paramètre obligatoire ``$select=*``

Pour chaque entité, écrit seulement le nom de chaque métrique temporelle
et sa dernière valeur (pas les 60 points), sans troncature.

AUCUN mot de passe n'est écrit. Sortie : C:\\Users\\<profil>\\prismviz_diag2.txt
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone

from PySide6.QtWidgets import QApplication, QMessageBox

from prismviz.prism_client import PrismClient
from prismviz.ui.connect_dialog import ConnectDialog

OUT_PATH = os.path.join(os.path.expanduser("~"), "prismviz_diag2.txt")
lines: list[str] = []


def log(s: str = "") -> None:
    lines.append(s)


def _is_timeseries(v) -> bool:
    return (
        isinstance(v, list)
        and len(v) > 0
        and isinstance(v[0], dict)
        and "timestamp" in v[0]
        and "value" in v[0]
    )


def describe_metrics(container: dict, prefix: str = "") -> int:
    """Logge chaque métrique temporelle : nom, nb de points, dernière valeur."""
    found = 0
    if not isinstance(container, dict):
        return 0
    for k, v in container.items():
        if isinstance(k, str) and k.startswith("$"):
            continue
        if _is_timeseries(v):
            # Réponses renvoyées du plus récent au plus ancien -> v[0] = dernier.
            last_val = v[0].get("value")
            last_ts = v[0].get("timestamp")
            log(f"    {prefix}{k}  | n={len(v)} | dernier={last_val} @ {last_ts}")
            found += 1
        elif k == "stats" and isinstance(v, dict):
            found += describe_metrics(v, prefix="stats/")
    return found


def report(title: str, r) -> None:
    log("=" * 78)
    log(title)
    log(f"URL    : {getattr(r, 'url', '?')}")
    log(f"STATUS : {getattr(r, 'status_code', '?')}")
    try:
        body = r.json()
    except Exception:
        log("(réponse non-JSON)")
        log((getattr(r, "text", "") or "")[:2000])
        log("")
        return
    data = (body or {}).get("data")
    if isinstance(data, dict):
        n = describe_metrics(data)
        if n == 0:
            log("  (aucune métrique temporelle trouvée au niveau data/stats)")
            log("  Clés présentes : " + ", ".join(
                k for k in data.keys() if not str(k).startswith("$")
            ))
    else:
        # Probablement une erreur : on dump le corps (court).
        log(json.dumps(body, indent=2, ensure_ascii=False, default=str)[:3000])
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

    log(f"Diagnostic PrismViz #2 — {datetime.now().isoformat()}")
    log(f"Host : {v['host']}:{v['port']}")
    log("")

    now = datetime.now(timezone.utc)
    start = (now - timedelta(hours=1)).isoformat()
    end = now.isoformat()
    base = {
        "$startTime": start,
        "$endTime": end,
        "$samplingInterval": 60,
        "$statType": "AVG",
    }

    def first(path):
        r = c.get(path, params={"$page": 0, "$limit": 1})
        return ((r.json() or {}).get("data") or [None])[0]

    # --- CLUSTER ---
    try:
        cl = first("clustermgmt/v4.0/config/clusters")
        cl_id = cl.get("extId")
        log(f"Cluster : {cl.get('name')}  extId={cl_id}")
        r = c.get(f"clustermgmt/v4.0/stats/clusters/{cl_id}", params=base)
        report("METRIQUES CLUSTER", r)
    except Exception as e:
        log(f"Cluster : {type(e).__name__}: {e}")
        log("")

    # --- HOST (corrigé : cluster.uuid) ---
    try:
        h = first("clustermgmt/v4.0/config/hosts")
        h_id = h.get("extId")
        cl_uuid = (h.get("cluster") or {}).get("uuid")
        log(f"Host : {h.get('hostName')}  extId={h_id}  cluster.uuid={cl_uuid}")
        r = c.get(
            f"clustermgmt/v4.0/stats/clusters/{cl_uuid}/hosts/{h_id}", params=base
        )
        report("METRIQUES HOST", r)
    except Exception as e:
        log(f"Host : {type(e).__name__}: {e}")
        log("")

    # --- VM (corrigé : $select=*) ---
    try:
        vm = first("vmm/v4.0/ahv/config/vms")
        vm_id = vm.get("extId")
        log(f"VM : {vm.get('name')}  extId={vm_id}")
        r = c.get(
            f"vmm/v4.0/ahv/stats/vms/{vm_id}", params={**base, "$select": "*"}
        )
        report("METRIQUES VM ($select=*)", r)
    except Exception as e:
        log(f"VM : {type(e).__name__}: {e}")
        log("")

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    QMessageBox.information(
        None,
        "Diagnostic #2 terminé",
        f"Fichier écrit :\n{OUT_PATH}\n\nEnvoyez ce fichier à Claude.",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
