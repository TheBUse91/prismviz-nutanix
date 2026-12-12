# PrismViz — consommation CPU / RAM de Nutanix Prism Central

Application Windows native (PySide6) qui se connecte à Prism Central, comme
`prismtool`, et **affiche graphiquement** la consommation CPU et RAM — jauges
pour l'instantané, courbe pour l'historique — d'un cluster, de tous les
clusters, d'un host, de tous les hosts ou d'une VM. Export en image (PNG) ou
Excel (.xlsx). Lecture seule (un compte *Prism Viewer* suffit).

Cible : Prism Central **7.x** (API v4).

## Lancer depuis les sources

```
pip install -r prismviz/requirements.txt
python main.py
```

Au lancement : adresse de Prism Central, port (9440), utilisateur (`admin`),
mot de passe, et la case « Ignorer le certificat (auto-signé) » cochée par
défaut. Puis la fenêtre principale s'ouvre.

> 📖 Documentation complète : [../docs/GUIDE_UTILISATEUR.md](../docs/GUIDE_UTILISATEUR.md)
> (utilisateurs) et [../docs/DOCUMENTATION_TECHNIQUE.md](../docs/DOCUMENTATION_TECHNIQUE.md)
> (conception et code).

## Utilisation

1. **Périmètre** (en haut à gauche) : *Un cluster*, *Tous les clusters*,
   *Un host*, *Tous les hosts*, *Une VM*. Les sélecteurs sont **éditables**
   (tapez un nom convivial ou un code). Dans *Un host*, un filtre restreint la
   liste aux hôtes d'un cluster.
2. Pour une entité seule : trois **jauges** (CPU + sockets/cœurs, Mémoire,
   Stockage) et une **courbe** historique (CPU %, RAM %, Stockage %). Le
   stockage est masqué pour une VM.
3. Boutons de **période** : 5 m, 15 m, 30 m, 45 m, 1 h, 2 h, 6 h, 12 h, 24 h,
   7 j, 14 j, 30 j, 60 j, 120 j, 240 j, 1 a. Un bouton **Démarrer/Arrêter**
   contrôle l'actualisation automatique.
4. Pour *Tous les clusters* / *Tous les hosts* : **tableau triable** (clic sur
   un en-tête). **Double-clic** sur une ligne → détail de l'entité.
5. **⬇ Export Image** : enregistre la vue en PNG. **⬇ Export Excel** :
   enregistre les données. Le nom de fichier est proposé automatiquement
   (ex. `UnHost_Windows-1-Site-A-HOST-WIN-A1_2026-12-12_18h28.xlsx`).

## Construire l'exécutable

```
build_exe.bat
```

Produit `dist\PrismViz.exe` (un seul fichier, PyInstaller). À construire sur
Windows.

> **Chemin court obligatoire.** Construisez depuis un dossier court
> (ex. `C:\PrismViz`). Un chemin très profond fait échouer `pip`/PyInstaller à
> cause de la limite Windows des 260 caractères. Vous pouvez aussi activer la
> prise en charge des chemins longs (stratégie « Activer les noms de chemins
> longs Win32 »).

## Tests

```
set QT_QPA_PLATFORM=offscreen
pytest
```

## Notes techniques

- Connexion reprise de `prismtool` : `requests`, auth basique, `https://<host>:9440/api`.
- Stats v4 : `clustermgmt/v4.0/stats/clusters/{id}`,
  `.../clusters/{clusterId}/hosts/{id}`, `vmm/v4.0/ahv/stats/vms/{id}`.
- La couche stats est **tolérante** : elle teste plusieurs noms de métriques et
  signale proprement un endpoint indisponible, pour s'adapter aux variantes de
  l'API v4.
