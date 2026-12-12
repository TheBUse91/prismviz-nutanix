# Documentation technique de PrismViz

> Ce document explique **comment PrismViz a été conçu et comment le code
> fonctionne**. Il est volontairement écrit pour être compréhensible par une
> personne qui **ne connaît pas la programmation**. Les termes techniques sont
> expliqués au fur et à mesure, et un **glossaire** se trouve à la fin.

---

## 1. Le but du projet

L'entreprise disposait déjà d'un outil interne appelé `prismtool` qui sait se
connecter à **Nutanix Prism Central** (le logiciel qui pilote l'infrastructure
de serveurs). L'idée de PrismViz était de reprendre **la même façon de se
connecter**, mais cette fois pour **dessiner des graphiques** de consommation
CPU, mémoire et stockage, au lieu d'afficher des chiffres bruts.

Contraintes de départ :

- Fonctionner sous **Windows**, sous forme d'un **programme autonome** (un seul
  fichier `.exe` à double-cliquer, sans rien installer).
- Être en **lecture seule** (ne jamais rien modifier dans Prism Central).
- Montrer l'**instantané** (jauges) **et** l'**historique** (courbes).
- Pouvoir **exporter** en image et en Excel.

---

## 2. Les « briques » utilisées (les technologies)

Un logiciel est assemblé à partir de briques existantes. Voici celles de
PrismViz, expliquées simplement.

| Brique | À quoi ça sert, en une phrase |
|--------|-------------------------------|
| **Python** | Le langage de programmation dans lequel le code est écrit. |
| **PySide6 (Qt)** | La bibliothèque qui dessine la **fenêtre**, les boutons, les menus. |
| **pyqtgraph** | La bibliothèque qui dessine les **courbes** rapidement. |
| **requests** | La bibliothèque qui **parle à Prism Central** par le réseau. |
| **openpyxl** | La bibliothèque qui **écrit des fichiers Excel** (.xlsx). |
| **PyInstaller** | L'outil qui **emballe tout en un seul `.exe`** autonome. |
| **pytest** | L'outil qui lance les **tests automatiques** pour vérifier que tout marche. |

> **Pourquoi un `.exe` ?** Normalement, pour lancer un programme Python, il faut
> d'abord installer Python et les bibliothèques. L'ordinateur qui accède à Prism
> Central n'avait pas Python et ne pouvait pas l'installer. PyInstaller résout
> cela : il met Python et toutes les briques **à l'intérieur** du fichier `.exe`,
> qui fonctionne alors tout seul.

---

## 3. Comment PrismViz parle à Prism Central (l'API)

### 3.1 Qu'est-ce qu'une API ?

Une **API** est une « prise » par laquelle un programme peut demander des
informations à un autre programme. Prism Central expose une API : on lui envoie
une **requête** (une question) sur le réseau, il renvoie une **réponse** (des
données).

PrismViz utilise l'**API v4** de Prism Central, à l'adresse
`https://<adresse>:9440/api/...`. Chaque type d'information a sa propre adresse,
appelée **endpoint** (« point d'accès »). Exemples :

- la liste des clusters : `clustermgmt/v4.0/config/clusters` ;
- les mesures d'un cluster : `clustermgmt/v4.0/stats/clusters/{identifiant}` ;
- les mesures d'un hôte : `.../stats/clusters/{idCluster}/hosts/{idHôte}` ;
- les mesures d'une VM : `vmm/v4.0/ahv/stats/vms/{identifiant}`.

### 3.2 Deux subtilités découvertes « en vrai »

Les API réelles réservent parfois des surprises. Deux points ont demandé un
travail de **diagnostic** contre un vrai Prism Central (version 7.6) :

1. **Les noms des mesures.** Une mesure de CPU n'est pas forcément appelée
   « CPU ». Sur ce Prism, le CPU s'appelle `hypervisorCpuUsagePpm` et la mémoire
   `aggregateHypervisorMemoryUsagePpm`. Ces valeurs sont en **ppm** (parties par
   million) : il faut diviser par 10 000 pour obtenir un pourcentage
   (par exemple 500 000 ppm = 50 %).

2. **La forme des réponses des VM est différente.** Pour les clusters et les
   hôtes, chaque mesure est une liste de points `{date, valeur}`. Pour une VM,
   la réponse est une **liste de moments**, chaque moment contenant toutes les
   mesures d'un coup. PrismViz possède donc **deux façons de lire** les réponses
   (une par forme). De plus, pour une VM, il faut demander explicitement le
   paramètre `$select=stats`, sinon les dates manquent.

Les petits programmes qui ont servi à découvrir cela sont dans le dossier
**`diagnostics/`** (voir § 7).

---

## 4. Comment le code est organisé

Le code est découpé en **fichiers spécialisés**, chacun avec une responsabilité
claire. C'est plus facile à comprendre et à corriger qu'un gros fichier unique.

```
main.py                 Démarre le programme
prismviz/
├─ app.py               Assemble le tout et ouvre la fenêtre
├─ prism_client.py      Parle à Prism Central (connexion, requêtes)
├─ entities.py          Récupère la liste des clusters / hosts / VMs
├─ labels.py            Donne un nom lisible aux clusters / hosts
├─ stats.py             Récupère les mesures et les met en forme
├─ worker.py            Fait le travail réseau en arrière-plan + agrège
├─ export.py            Écrit les fichiers Excel / image, nomme les fichiers
└─ ui/                  L'interface graphique
   ├─ connect_dialog.py La fenêtre de connexion
   ├─ main_window.py    La fenêtre principale (menus, boutons, logique)
   ├─ gauges.py         Le dessin d'une jauge ronde
   ├─ entity_view.py    La vue « jauges + courbe » d'une entité
   └─ table_view.py     Le tableau des vues « Tous les … »
```

### 4.1 Le rôle de chaque fichier

- **`prism_client.py`** — la « prise téléphonique ». Il ouvre une session
  réseau sécurisée vers Prism Central, ajoute l'identifiant/mot de passe, et
  envoie les requêtes. Il transforme les erreurs réseau en messages clairs
  (identifiants invalides, serveur injoignable, problème de certificat…).

- **`entities.py`** — il demande à Prism la liste des clusters, des hôtes et des
  VMs, et range chaque élément dans une petite fiche (`Entity`) contenant son
  nom, son identifiant, sa mémoire, son nombre de cœurs, etc. Il calcule aussi,
  pour un cluster, le total de sockets/cœurs en additionnant ses hôtes.

- **`labels.py`** — un simple annuaire : il traduit un code technique
  (ex. `CLUSTER-WIN-A`) en nom lisible (ex. « Cluster Windows Site A -
  CLUSTER-WIN-A »). Si un code est inconnu, il garde le code tel quel.

- **`stats.py`** — le cœur « données ». Il construit la requête de mesures (avec
  la bonne période), lit la réponse (dans ses deux formes possibles), convertit
  les ppm en pourcentages et les octets en Go/To, et calcule les valeurs
  dérivées (par exemple les Go utilisés = pourcentage × capacité). Il est
  **tolérant** : il essaie plusieurs noms de mesures et signale proprement une
  mesure indisponible, plutôt que d'afficher une courbe vide sans explication.

- **`worker.py`** — Prism peut être lent à répondre. Pour que la fenêtre ne
  **gèle** pas, les requêtes sont exécutées dans un **fil d'exécution** séparé
  (en arrière-plan). Ce fichier gère aussi l'**agrégation** « Tous les hosts /
  clusters » : il interroge chaque entité et, si une réponse arrive vide à cause
  d'une surcharge passagère de Prism, il **réessaie** automatiquement.

- **`export.py`** — il écrit les fichiers Excel (une feuille « Instantané » et
  une feuille « Historique » pour une entité ; un tableau pour une vue
  agrégée), capture l'écran en PNG, et compose le **nom de fichier** proposé
  (ex. `UneVM_web-01_2026-12-12_18h28.png`).

- **`ui/`** — tout ce qui est visible : la fenêtre de connexion, la fenêtre
  principale avec ses menus et boutons, le dessin des jauges, la vue d'une
  entité et le tableau.

### 4.2 Le chemin des données (ce qui se passe quand vous cliquez)

```
1. Vous vous connectez         -> prism_client ouvre la session
2. L'appli liste les entités   -> entities (clusters, hosts, VMs)
3. Vous choisissez un périmètre
   et une période               -> main_window prépare la demande
4. Le travail part en fond      -> worker lance stats.fetch_entity_usage
5. stats lit et met en forme    -> pourcentages, Go/To, valeurs dérivées
6. L'affichage se met à jour    -> entity_view (jauges + courbe) ou table_view
7. (toutes les 30 s)            -> on recommence à l'étape 4 si l'auto est active
8. Export                       -> export.py écrit le PNG ou le .xlsx
```

---

## 5. La méthode de développement : les tests d'abord (TDD)

PrismViz a été construit avec la méthode **TDD** (*Test-Driven Development*,
« développement piloté par les tests ») :

1. On écrit d'abord un **test** qui décrit ce que le code devrait faire.
2. On vérifie que ce test **échoue** (puisque le code n'existe pas encore).
3. On écrit le code **minimal** pour que le test **réussisse**.
4. On nettoie, et on recommence pour la fonction suivante.

L'intérêt : chaque morceau est **prouvé** par un test. Si une modification casse
quelque chose plus tard, un test devient rouge et prévient immédiatement. Le
projet compte **plus de 90 tests automatiques** (dossier `tests/`).

Pour lancer les tests (si vous avez installé Python et les briques) :

```
set QT_QPA_PLATFORM=offscreen
pytest
```

(`QT_QPA_PLATFORM=offscreen` dit à l'interface de ne pas s'afficher pendant les
tests, ce qui permet de les lancer sans écran.)

---

## 6. Fabriquer le `PrismViz.exe` soi-même

Vous n'avez **pas besoin** de cela pour utiliser l'application (téléchargez
simplement l'`.exe` dans les Releases). Mais si vous voulez le reconstruire à
partir du code, voici la procédure sur un PC **Windows**.

### 6.1 Installer Python

1. Allez sur <https://www.python.org/downloads/> et installez **Python 3.11 ou
   plus récent**.
2. **Important** : à l'installation, cochez la case **« Add Python to PATH »**.

### 6.2 Récupérer le code

- Soit téléchargez le dépôt en ZIP (bouton vert **« Code » → « Download ZIP »**)
  et décompressez-le ;
- soit, si vous connaissez `git` : `git clone <adresse du dépôt>`.

> ⚠️ **Choisissez un dossier au chemin court**, par exemple `C:\PrismViz`.
> Un chemin très long (dossiers imbriqués) fait échouer la construction à cause
> d'une limite de Windows (260 caractères).

### 6.3 Lancer la construction

Double-cliquez sur **`build_exe.bat`**, ou dans une invite de commandes placée
dans le dossier :

```
build_exe.bat
```

Le script crée un environnement isolé, installe les briques nécessaires, puis
fabrique le fichier. À la fin, vous trouvez votre programme dans :

```
dist\PrismViz.exe
```

### 6.4 Ce que fait exactement le script

```bat
python -m venv .buildvenv        (crée un « bac à sable » isolé)
pip install -r prismviz\requirements.txt pyinstaller   (installe les briques)
pyinstaller --onefile --windowed --name PrismViz --collect-all pyqtgraph main.py
```

- `--onefile` : un seul fichier `.exe`.
- `--windowed` : pas de fenêtre noire de console au lancement.
- `--collect-all pyqtgraph` : embarque toute la bibliothèque de courbes.

---

## 7. Les outils de diagnostic (`diagnostics/`)

Pendant le développement, il a fallu **découvrir les noms exacts des mesures**
et la **forme des réponses** de l'API, car ils varient selon les versions de
Prism. Les petits programmes `diag.py`, `diag2.py` et `diag3.py` ont été compilés
en `.exe` et exécutés sur la machine reliée à Prism Central ; ils écrivent un
fichier texte listant les mesures réellement disponibles et des exemples de
réponses. C'est ainsi qu'ont été identifiés `hypervisorCpuUsagePpm`,
`aggregateHypervisorMemoryUsagePpm`, le `$select=stats` des VM, etc.

Ces outils ne servent qu'au développement ; ils ne sont pas nécessaires pour
utiliser PrismViz. **Ils n'enregistrent jamais le mot de passe** dans leur
fichier de sortie.

---

## 8. Glossaire

| Terme | Explication simple |
|-------|--------------------|
| **API** | « Prise » par laquelle un programme demande des données à un autre. |
| **Endpoint** | Adresse précise d'une information dans une API. |
| **Requête / Réponse** | La question envoyée / les données reçues. |
| **ppm** | « Parties par million ». 500 000 ppm = 50 %. |
| **Octet / Go / To** | Unités de taille mémoire/disque (1 To = 1024 Go). |
| **CPU** | Le processeur (puissance de calcul). |
| **RAM** | La mémoire vive. |
| **Socket / Cœur** | Un socket est un emplacement de processeur ; un cœur est une unité de calcul à l'intérieur. |
| **Cluster / Host / VM** | Groupe de serveurs / un serveur / une machine virtuelle. |
| **Python** | Le langage de programmation du projet. |
| **Bibliothèque** | Une « brique » de code réutilisable (PySide6, requests…). |
| **PyInstaller** | Outil qui emballe le programme en un seul `.exe`. |
| **venv** | « Environnement virtuel » : un bac à sable isolé pour les briques. |
| **TDD** | Méthode « on écrit le test avant le code ». |
| **Test automatique** | Petit programme qui vérifie qu'une fonction donne le bon résultat. |

---

*PrismViz — documentation technique. Pour l'utilisation au quotidien, voir
[GUIDE_UTILISATEUR.md](GUIDE_UTILISATEUR.md).*
