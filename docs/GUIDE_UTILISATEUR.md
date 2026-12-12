# Guide d'utilisation de PrismViz

Ce guide s'adresse à **tout le monde**, y compris aux personnes qui ne
connaissent rien à l'informatique technique. Aucune installation compliquée,
aucune ligne de commande : on télécharge un fichier, on double-clique, on
utilise.

---

## 1. Qu'est-ce que PrismViz ?

Nutanix **Prism Central** est l'outil qui supervise votre infrastructure
(serveurs, machines virtuelles). Il contient beaucoup de chiffres, mais ils ne
sont pas toujours faciles à visualiser.

**PrismViz** va chercher ces chiffres et les transforme en **images simples** :

- des **jauges rondes** (comme des compteurs) qui montrent l'état actuel ;
- des **courbes** qui montrent l'évolution dans le temps.

Vous pouvez regarder un serveur, un groupe de serveurs (un « cluster »), ou une
machine virtuelle, et voir d'un coup d'œil si le processeur (CPU), la mémoire
(RAM) ou le stockage sont très utilisés.

> PrismViz **ne modifie rien**. Il se contente de lire et d'afficher. Il n'y a
> aucun risque pour votre infrastructure.

---

## 2. Installation (il n'y en a presque pas)

1. Sur la page du projet, ouvrez la section **« Releases »**.
2. Téléchargez le fichier **`PrismViz.exe`**.
3. Placez-le où vous voulez (par exemple sur le Bureau).
4. **Double-cliquez** dessus pour le lancer.

### « Windows a protégé votre ordinateur »

La première fois, Windows peut afficher un écran bleu avec ce message. C'est
normal : le fichier n'a pas été acheté auprès d'un éditeur enregistré. Pour
continuer :

1. Cliquez sur **« Informations complémentaires »**.
2. Puis sur **« Exécuter quand même »**.

Le programme s'ouvre. Vous n'aurez à faire cela qu'une seule fois.

---

## 3. Se connecter à Prism Central

À l'ouverture, une petite fenêtre vous demande :

| Champ | Ce qu'il faut mettre |
|-------|----------------------|
| **Adresse** | L'adresse de votre Prism Central (ex. `prism-central.example.local`) |
| **Port** | `9440` (déjà rempli, ne pas changer en général) |
| **Utilisateur** | Votre identifiant Prism (ex. `admin` ou un compte de consultation) |
| **Mot de passe** | Votre mot de passe Prism |
| **Ignorer le certificat** | Laissez **coché** si Prism utilise un certificat interne (cas le plus courant) |

Cliquez sur **Connexion**. La fenêtre principale s'ouvre.

> 🔒 Le mot de passe sert uniquement à se connecter à votre Prism Central. Il
> n'est enregistré nulle part.

---

## 4. La fenêtre principale

En haut, vous trouvez les commandes ; en dessous, l'affichage graphique.

### 4.1 Choisir ce que l'on regarde : le « Périmètre »

Le premier menu déroulant, **Périmètre**, propose :

- **Un cluster** — un groupe de serveurs précis.
- **Tous les clusters** — un tableau avec tous les clusters.
- **Un host** — un serveur précis.
- **Tous les hosts** — un tableau avec tous les serveurs.
- **Une VM** — une machine virtuelle précise.

Selon votre choix, un ou plusieurs menus apparaissent à côté pour sélectionner
l'élément voulu.

### 4.2 Taper un nom au lieu de chercher dans la liste

Les listes de clusters, d'hôtes et de VMs peuvent être longues. Vous pouvez
**cliquer dans la case et taper** :

- une partie du nom (ex. `windows`, `linux`, `sandbox`) ;
- ou le code technique (ex. `HOST-WIN-A1`).

La liste se filtre automatiquement pendant que vous tapez.

### 4.3 Filtrer les hôtes par cluster

Dans le périmètre **Un host**, un menu **« Filtrer par cluster… »** permet de
n'afficher que les hôtes d'un cluster donné. Choisissez **« Tous les clusters »**
pour revoir tous les hôtes.

### 4.4 Les jauges (état instantané)

Pour un cluster, un host ou une VM, vous voyez des **jauges rondes** :

- **CPU** — pourcentage d'utilisation du processeur. En dessous : le nombre de
  **sockets** et de **cœurs** (pour un cluster/host).
- **Mémoire** — pourcentage de RAM utilisée. En dessous : Go utilisés / Go totaux.
- **Stockage** — pourcentage d'espace disque utilisé. En dessous : utilisé / total.
  *(Le stockage n'est pas affiché pour une VM.)*

La couleur de la jauge change selon le niveau : **vert** (normal), **orange**
(élevé), **rouge** (critique).

### 4.5 La courbe (historique)

Sous les jauges, une **courbe** montre l'évolution dans le temps : CPU % (bleu),
RAM % (vert), Stockage % (orange).

### 4.6 Choisir la période

Les **boutons de période** permettent de choisir la durée affichée :

```
5 m   15 m   30 m   45 m   1 h   2 h   6 h   12 h   24 h
7 j   14 j   30 j   60 j   120 j   240 j   1 a
```

(`m` = minutes, `h` = heures, `j` = jours, `a` = année.)

> ⚠️ Pour les très longues périodes (120 j, 240 j, 1 a), Prism Central ne
> conserve pas toujours autant d'historique. Si la courbe est vide ou courte,
> c'est que Prism n'a pas gardé ces données — ce n'est pas un défaut de PrismViz.

### 4.7 Le tableau (Tous les clusters / Tous les hosts)

Dans ces deux périmètres, vous obtenez un **tableau** avec une ligne par
entité : CPU %, RAM % (et Go), Stockage %. Cliquez sur un **en-tête de colonne**
pour trier. **Double-cliquez** sur une ligne pour ouvrir le détail (jauges +
courbe) de cette entité.

### 4.8 Démarrer / Arrêter l'actualisation automatique

Par défaut, l'affichage se met à jour tout seul régulièrement. Le bouton
**« ⏸ Arrêter l'actualisation »** met l'auto-actualisation en pause (il devient
**« ▶ Démarrer l'actualisation »**). Même en pause, changer de périmètre, de
période ou d'entité recharge les données.

### 4.9 Exporter

- **⬇ Export Image** : enregistre l'écran affiché en image PNG.
- **⬇ Export Excel** : enregistre les données dans un fichier Excel (.xlsx).

Le nom du fichier est proposé automatiquement, par exemple :

```
UneVM_web-01_2026-12-12_18h28.png
UnHost_Windows-1-Site-A-HOST-WIN-A1_2026-12-12_18h28.xlsx
TousLesHosts_2026-12-12_18h28.xlsx
```

Vous pouvez bien sûr changer ce nom avant d'enregistrer.

---

## 5. Problèmes fréquents

| Symptôme | Cause probable / solution |
|----------|---------------------------|
| « Erreur de connexion » | Adresse ou port incorrects, ou Prism Central injoignable depuis votre PC. |
| « Identifiants invalides » | Vérifiez l'utilisateur et le mot de passe. |
| Erreur de certificat | Laissez la case « Ignorer le certificat » cochée. |
| Une courbe reste vide | Normal pour les très longues périodes (voir § 4.6). |
| Un host n'affiche rien pendant une seconde | L'application réessaie automatiquement ; patientez le prochain rafraîchissement. |

---

## 6. En résumé

1. Téléchargez `PrismViz.exe` depuis les Releases.
2. Double-cliquez, connectez-vous à Prism Central.
3. Choisissez un périmètre, une entité, une période.
4. Lisez les jauges et la courbe ; exportez si besoin.

Bonne supervision ! 🚀
