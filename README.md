# PrismViz

**PrismViz** est une application Windows qui se connecte à un **Nutanix Prism
Central** et affiche de façon graphique la consommation **CPU, mémoire (RAM) et
stockage** d'un cluster, de tous les clusters, d'un hôte (host), de tous les
hôtes ou d'une machine virtuelle (VM).

Elle montre, pour chaque entité :

- des **jauges** circulaires pour l'instant présent (le « maintenant ») ;
- une **courbe** pour l'historique (la dernière heure, le dernier jour, etc.) ;
- et permet d'**exporter** ce que l'on voit en **image (PNG)** ou en **Excel (.xlsx)**.

L'application est en **lecture seule** : elle ne fait que lire des informations
dans Prism Central, elle ne modifie jamais rien. Un simple compte de consultation
(*Prism Viewer*) suffit.

> Cible : Nutanix Prism Central **7.x** (API v4).

---

## 📥 Je veux juste utiliser l'application (aucune connaissance technique requise)

1. Allez dans la section **« Releases »** de ce dépôt GitHub (colonne de droite
   sur la page d'accueil).
2. Téléchargez le fichier **`PrismViz.exe`**.
3. Double-cliquez dessus. (Windows peut afficher un avertissement « éditeur
   inconnu » car le fichier n'est pas signé : cliquez sur *Informations
   complémentaires* puis *Exécuter quand même*.)
4. Renseignez l'adresse de votre Prism Central, puis utilisez l'application.

👉 **Le mode d'emploi complet, pas à pas, est dans
[docs/GUIDE_UTILISATEUR.md](docs/GUIDE_UTILISATEUR.md).**

---

## 🧰 Je veux comprendre comment c'est fait, ou reconstruire le programme

Tout est expliqué — même pour quelqu'un qui ne connaît pas la programmation —
dans **[docs/DOCUMENTATION_TECHNIQUE.md](docs/DOCUMENTATION_TECHNIQUE.md)** :
les technologies utilisées, l'organisation du code, le fonctionnement, et la
procédure pour fabriquer soi-même le `PrismViz.exe` à partir du code source.

---

## Aperçu des fonctionnalités

| Fonction | Description |
|----------|-------------|
| 5 périmètres | Un cluster · Tous les clusters · Un host · Tous les hosts · Une VM |
| Jauges instantanées | CPU (avec sockets/cœurs), Mémoire (Go utilisés/total), Stockage (utilisé/total) |
| Courbes historiques | CPU %, RAM %, Stockage % |
| 16 périodes | 5 m, 15 m, 30 m, 45 m, 1 h, 2 h, 6 h, 12 h, 24 h, 7 j, 14 j, 30 j, 60 j, 120 j, 240 j, 1 a |
| Actualisation auto | Bouton Démarrer / Arrêter |
| Noms conviviaux | Les clusters/hosts s'affichent avec un nom lisible (ex. « Cluster Windows Site A ») |
| Recherche | On peut taper un nom ou un code dans les sélecteurs |
| Filtre par cluster | Dans « Un host », on restreint la liste aux hôtes d'un cluster |
| Export | Image (PNG) et Excel (.xlsx), avec un nom de fichier automatique |

---

## Personnaliser les noms conviviaux

Les noms de clusters et d'hôtes fournis dans ce dépôt sont des **exemples
fictifs** (« Cluster Windows Site A », « Host Linux #1 Site B »…), sans lien
avec une infrastructure réelle. Pour afficher **vos propres noms** à la place
des codes techniques renvoyés par Prism Central, modifiez le fichier
[`prismviz/labels.py`](prismviz/labels.py) :

1. Ouvrez `prismviz/labels.py` dans un éditeur de texte.
2. Dans les tables `_CLUSTERS` et `_HOSTS`, remplacez chaque ligne par vos
   données, au format `"CODE-PRISM": "Nom lisible"` — le **code** est le nom
   exact renvoyé par Prism Central, le **nom lisible** est ce que vous voulez
   voir à l'écran. Exemple (codes à remplacer par les vôtres) :

   ```python
   _CLUSTERS = {
       "VOTRE-CODE-CLUSTER-1": "Cluster Windows Bâtiment principal",
   }
   _HOSTS = {
       "VOTRE-CODE-HOTE-1": "Serveur Windows n°1 Bâtiment principal",
   }
   ```

3. Le code est automatiquement ajouté en suffixe à l'affichage (pour rester
   recherchable), donc n'écrivez que le nom lisible dans la valeur.
4. Un code **absent** de ces tables s'affiche tel quel (le nom brut de Prism).
   Vous pouvez donc ne renseigner que les entités qui vous intéressent, voire
   **laisser les tables vides** : l'application affichera alors simplement les
   noms Prism bruts.

> 💡 Pour que ce changement se retrouve dans le `PrismViz.exe`, il faut
> **reconstruire l'exécutable** après modification — voir la procédure dans
> [docs/DOCUMENTATION_TECHNIQUE.md](docs/DOCUMENTATION_TECHNIQUE.md).
> Les noms ne sont **pas** modifiables depuis l'application elle-même.

---

## Structure du dépôt

```
PrismViz/
├─ main.py                  Point d'entrée du programme
├─ build_exe.bat            Script qui fabrique PrismViz.exe
├─ prismviz/                Le code de l'application
│  ├─ prism_client.py       Dialogue réseau avec Prism Central
│  ├─ entities.py           Liste des clusters / hosts / VMs
│  ├─ stats.py              Récupération et mise en forme des mesures
│  ├─ labels.py             Noms conviviaux des clusters / hosts
│  ├─ worker.py             Travaux réseau en arrière-plan + agrégation
│  ├─ export.py             Export Excel / image + noms de fichiers
│  └─ ui/                   L'interface graphique (fenêtre, jauges, tableaux…)
├─ tests/                   Les tests automatiques (90+ tests)
├─ diagnostics/             Outils de diagnostic de l'API (voir doc technique)
└─ docs/                    La documentation
```

## Licence

Usage interne. © 2026.
