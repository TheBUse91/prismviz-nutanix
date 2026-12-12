"""Noms conviviaux pour clusters et hosts.

Les entrées ci-dessous sont des EXEMPLES FICTIFS : remplacez-les par vos
propres clusters/hosts. La clé est le nom renvoyé par Prism Central (le code,
ex. ``CLUSTER-WIN-A``) ; la valeur affichée embarque le code pour rester
recherchable. ``display_name`` renvoie le libellé convivial, ou le nom brut
si le code est inconnu — donc laisser la table vide fonctionne aussi
(l'application affiche alors les noms Prism bruts).
"""
from __future__ import annotations

# code -> description (le code est ajouté automatiquement en suffixe)
_CLUSTERS = {
    "CLUSTER-WIN-A": "Cluster Windows Site A",
    "CLUSTER-WIN-B": "Cluster Windows Site B",
    "CLUSTER-LNX-A": "Cluster Linux Site A",
    "CLUSTER-LNX-B": "Cluster Linux Site B",
    "CLUSTER-BKP-A": "Cluster Backup/VDI Site A",
    "CLUSTER-BKP-B": "Cluster Backup/VDI Site B",
    "CLUSTER-DMZ-A": "Cluster DMZ Site A",
    "CLUSTER-DMZ-B": "Cluster DMZ Site B",
    "CLUSTER-SBX-A": "Cluster Sandbox Site A",
    "CLUSTER-SBX-B": "Cluster Sandbox Site B",
    "CLUSTER-QW": "Cluster Quorum/Witness",
}

_HOSTS = {
    # Windows
    "HOST-WIN-A1": "Host Windows #1 Site A",
    "HOST-WIN-A2": "Host Windows #2 Site A",
    "HOST-WIN-A3": "Host Windows #3 Site A",
    "HOST-WIN-A4": "Host Windows #4 Site A",
    "HOST-WIN-B1": "Host Windows #1 Site B",
    "HOST-WIN-B2": "Host Windows #2 Site B",
    "HOST-WIN-B3": "Host Windows #3 Site B",
    "HOST-WIN-B4": "Host Windows #4 Site B",
    # Linux (0205 = 5e nœud)
    "HOST-LNX-A1": "Host Linux #1 Site A",
    "HOST-LNX-A2": "Host Linux #2 Site A",
    "HOST-LNX-A3": "Host Linux #3 Site A",
    "HOST-LNX-A4": "Host Linux #4 Site A",
    "HOST-LNX-A5": "Host Linux #5 Site A",
    "HOST-LNX-B1": "Host Linux #1 Site B",
    "HOST-LNX-B2": "Host Linux #2 Site B",
    "HOST-LNX-B3": "Host Linux #3 Site B",
    "HOST-LNX-B4": "Host Linux #4 Site B",
    "HOST-LNX-B5": "Host Linux #5 Site B",
    # Backup/VDI
    "HOST-BKP-A1": "Host Backup/VDI #1 Site A",
    "HOST-BKP-A2": "Host Backup/VDI #2 Site A",
    "HOST-BKP-A3": "Host Backup/VDI #3 Site A",
    "HOST-BKP-A4": "Host Backup/VDI #4 Site A",
    "HOST-BKP-B1": "Host Backup/VDI #1 Site B",
    "HOST-BKP-B2": "Host Backup/VDI #2 Site B",
    "HOST-BKP-B3": "Host Backup/VDI #3 Site B",
    "HOST-BKP-B4": "Host Backup/VDI #4 Site B",
    # DMZ
    "HOST-DMZ-A1": "Host DMZ #1 Site A",
    "HOST-DMZ-A2": "Host DMZ #2 Site A",
    "HOST-DMZ-A3": "Host DMZ #3 Site A",
    "HOST-DMZ-B1": "Host DMZ #1 Site B",
    "HOST-DMZ-B2": "Host DMZ #2 Site B",
    "HOST-DMZ-B3": "Host DMZ #3 Site B",
    # Sandbox
    "HOST-SBX-A1": "Host Sandbox #1 Site A",
    "HOST-SBX-A2": "Host Sandbox #2 Site A",
    "HOST-SBX-A3": "Host Sandbox #3 Site A",
    "HOST-SBX-B1": "Host Sandbox #1 Site B",
    "HOST-SBX-B2": "Host Sandbox #2 Site B",
    "HOST-SBX-B3": "Host Sandbox #3 Site B",
    # Quorum/Witness (vrais noms = 01xx)
    "HOST-QW-1": "Host QuorumWitness #1",
    "HOST-QW-2": "Host QuorumWitness #2",
    "HOST-QW-3": "Host QuorumWitness #3",
}

CLUSTER_LABELS = {code: f"{desc} - {code}" for code, desc in _CLUSTERS.items()}
HOST_LABELS = {code: f"{desc} - {code}" for code, desc in _HOSTS.items()}


def display_name(kind: str, name: str | None) -> str | None:
    """Libellé convivial pour un cluster/host ; nom brut sinon (et pour les VMs)."""
    if not name:
        return name
    table = {"cluster": CLUSTER_LABELS, "host": HOST_LABELS}.get(kind, {})
    return table.get(name, name)
