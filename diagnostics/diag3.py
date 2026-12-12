"""Diagnostic PrismViz #3 : stats VM (vraie VM applicative, variantes $select).

Le diagnostic précédent testait la 1re VM de la liste = une PCVM (VM système),
qui n'a pas forcément de stats. Ici on choisit une VM NON système (nom ne
commençant pas par « NTNX- ») et on essaie plusieurs formes de $select, en
affichant la réponse brute (compacte) de chacune.

AUCUN mot de passe n'est écrit. Sortie : C:\\Users\\<profil>\\prismviz_diag3.txt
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

OUT_PATH = os.path.join(os.path.expanduser("~"), "prismviz_diag3.txt")
lines: list[str] = []


def log(s: str = "") -> None:
    lines.append(s)


def _is_ts(v) -> bool:
    return (
        isinstance(v, list) and len(v) > 0 and isinstance(v[0], dict)
        and "timestamp" in v[0] and "value" in v[0]
    )


def dump(title: str, r) -> None:
    log("=" * 78)
    log(title)
    log(f"URL    : {getattr(r, 'url', '?')}")
    log(f"STATUS : {getattr(r, 'status_code', '?')}")
    try:
        body = r.json()
    except Exception:
        log((getattr(r, "text", "") or "")[:2000])
        log("")
        return
    data = (body or {}).get("data")
    # Si des métriques temporelles existent, on liste juste leurs noms + dernier.
    listed = False
    containers = []
    if isinstance(data, dict):
        containers.append(("", data))
        if isinstance(data.get("stats"), dict):
            containers.append(("stats/", data["stats"]))
    for prefix, cont in containers:
        for k, v in cont.items():
            if isinstance(k, str) and k.startswith("$"):
                continue
            if _is_ts(v):
                log(f"    {prefix}{k} | n={len(v)} | dernier={v[0].get('value')}")
                listed = True
    if not listed:
        log(json.dumps(body, indent=2, ensure_ascii=False, default=str)[:6000])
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
    log(f"Diagnostic PrismViz #3 (VM) — {datetime.now().isoformat()}")
    log("")

    vms = ent.list_vms(c)
    log(f"Nombre de VMs : {len(vms)}")
    # On choisit une VM applicative : nom ne commençant pas par NTNX-.
    candidates = [
        vm for vm in vms
        if vm.name and not vm.name.upper().startswith("NTNX-") and vm.ext_id
    ]
    chosen = candidates[0] if candidates else (vms[0] if vms else None)
    log("Quelques VMs : " + ", ".join(
        (vm.name or "?") for vm in vms[:15]
    ))
    if chosen is None:
        log("Aucune VM trouvée.")
        with open(OUT_PATH, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        QMessageBox.information(None, "Diagnostic #3", f"Fichier : {OUT_PATH}")
        return 0
    log(f"VM choisie : {chosen.name}  extId={chosen.ext_id}")
    log("")

    now = datetime.now(timezone.utc)
    base = {
        "$startTime": (now - timedelta(hours=1)).isoformat(),
        "$endTime": now.isoformat(),
        "$samplingInterval": 60,
        "$statType": "AVG",
    }
    path = f"vmm/v4.0/ahv/stats/vms/{chosen.ext_id}"

    variants = [
        ("A: $select=stats/hypervisorCpuUsagePpm,stats/memoryUsagePpm",
         {**base, "$select": "stats/hypervisorCpuUsagePpm,stats/memoryUsagePpm"}),
        ("B: $select=hypervisorCpuUsagePpm,memoryUsagePpm (sans prefixe)",
         {**base, "$select": "hypervisorCpuUsagePpm,memoryUsagePpm"}),
        ("C: $select=stats", {**base, "$select": "stats"}),
        ("D: $select=stats/*", {**base, "$select": "stats/*"}),
        ("E: $select=*", {**base, "$select": "*"}),
        ("F: sans $select", dict(base)),
    ]
    for title, params in variants:
        try:
            r = c.get(path, params=params)
            dump(title, r)
        except Exception as e:
            log("=" * 78)
            log(title)
            log(f"EXCEPTION : {type(e).__name__}: {e}")
            log("")

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    QMessageBox.information(
        None, "Diagnostic #3 terminé",
        f"Fichier écrit :\n{OUT_PATH}\n\nEnvoyez ce fichier à Claude.",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
