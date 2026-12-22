<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Transformez vos idées en spécifications validées, en tâches et en plans d'implémentation.</strong><br />
  Sept skills pour agents de code. Le travail est conservé dans des fichiers que vous pouvez lire, comparer et committer.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <strong>Français</strong> · <a href="README.ko.md">한국어</a>
</p>

## Démo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Installation

```sh
# macOS et Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# Skills CLI (nécessite Node)
npx skills add jonaskahn/specwright -g
```

Les scripts d'installation demandent pour quels agents installer et s'appliquent par défaut à tous vos projets.
Utilisez `--project` / `-Project` pour n'installer que dans le projet courant. Relancez pour mettre à jour.

**Prérequis :** Python 3.10+ et Git ; uniquement la bibliothèque standard de Python. La console locale
nécessite Node 24+. Les scripts d'installation eux-mêmes n'ont besoin ni de Python ni de Node.
Pour épingler une version ou installer les plugins Claude Code, voir les [options d'installation](docs/install.md).

## Utilisation

Dans votre dépôt, dites à votre agent de code :

```text
start a spec for the refunds flow
```

Specwright crée `.specwright/`, vous interroge sur le périmètre et vos préférences de travail,
puis vous guide à travers l'objectif, le découpage en fonctionnalités, les spécifications et les tâches.
Vous validez l'objectif, le découpage et les fonctionnalités, et vous confirmez les tâches avant la planification.

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Exemple de conversation, de l'idée de remboursements aux fonctionnalités validées" width="920" />
</p>

Poursuivez en langage naturel, ou utilisez `/sw-start`, `/sw-craft` et les autres noms de skills :

```text
import these docs
continue
accept FEAT-001
plan FEAT-001
verify FEAT-001
change FEAT-001: allow refunds up to 30 days
open the console
publish FEAT-001 to Jira
resume REF:FEAT-004
```

Une fois le plan prêt, donnez `plans/prompts/SESSION-1.md` à votre agent de code.
Exécutez un prompt de session à la fois ; chacun contient des vérifications et des commandes pour consigner l'avancement.
Après l'implémentation, utilisez `verify FEAT-001` pour contrôler les preuves d'achèvement.

## Fonctionnement

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Cycle de vie d'une fonctionnalité : cadrage, spécification, validation, planification et publication facultative" width="920" />
</p>

- **Les fonctionnalités (features)** définissent les résultats attendus, les critères d'acceptation, les règles et les contraintes.
- **Les tâches (tasks)** relient le travail d'implémentation aux critères d'acceptation.
- **Les plans (plans)** nomment les fichiers, les modifications, les vérifications et des prompts de code à l'échelle d'une session.
- **Les groupes (groups)** organisent les fonctionnalités liées ; **les jalons (milestones)** fixent l'ordre de livraison ; **les étiquettes (tags)** classent le travail.
- **Les validations** sont liées au contenu exact. Une modification peut exiger une nouvelle validation.
- **L'achèvement** exige des résultats de vérification consignés et un contrôle par rapport à la Definition of Done.

Chaque fonctionnalité avance indépendamment. Specwright rédige les spécifications et les plans ;
votre agent de code les implémente et exécute les vérifications. La publication dans un outil de suivi est facultative
et nécessite une demande explicite, une simulation et une nouvelle confirmation.

### `sw-start` — initialiser et reprendre

Crée l'espace de travail, lit l'état enregistré et oriente les demandes. Servez-vous-en pour définir la stack,
organiser les projets et les jalons, ou reprendre une fonctionnalité précise. `continue` fait avancer le périmètre courant ;
`resume REF:FEAT-004` cible cet élément.

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="Reprendre une fonctionnalité nommée à partir de son état enregistré" width="920" />
</p>

### `sw-craft` — définir le travail

Importe le matériau source, analyse le comportement existant, clarifie l'objectif et découpe le périmètre en fonctionnalités.
Rédige les critères d'acceptation, les règles, les diagrammes et les tâches, puis recueille votre validation.
Les questions sans réponse restent explicites ; la revue complète fait intervenir des relecteurs indépendants.

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="Analyser le comportement actuel des remboursements avant de spécifier des changements" width="920" />
</p>

### `sw-forge` — planifier et vérifier

Transforme les fonctionnalités validées et les tâches confirmées en plans détaillés fichier par fichier et en prompts `SESSION-n.md`.
Consigne l'avancement de l'implémentation et vérifie les preuves d'achèvement.
Demandez `plan FEAT-001`, puis `verify FEAT-001` après les sessions de code.

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="Confirmer la stack et générer un plan d'implémentation avec des prompts de session" width="920" />
</p>

### `sw-ship` — publier dans un outil de suivi

Publie à la demande les fonctionnalités et les tâches validées dans Jira, GitHub ou GitLab.
Choisissez les fonctionnalités, les tâches ou les deux, relisez les modifications proposées, puis confirmez la publication.

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="Relire et confirmer la simulation d'une publication" width="920" />
</p>

### `sw-view` — parcourir et décider

Demandez `open the console` pour ouvrir une interface web locale sur `http://127.0.0.1:4173`.
Parcourez le travail, les dépendances et la traçabilité ; répondez aux questions, validez des fonctionnalités et confirmez des tâches.
Les actions obéissent aux mêmes règles de validation que les scripts des agents, et les données se mettent à jour pendant que les agents travaillent.

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="Démarrer la console locale avec les données actuelles de l'espace de travail" width="920" />
</p>

### `sw-proof` — générer des tests manuels

Lancez `/sw-proof FEAT-001` ou `/sw-proof refunds` pour générer des cas de test manuels à partir des fonctionnalités validées.
La sortie est au format CSV ou JSON, et la console affiche la couverture des critères et les lacunes. Ce skill ne s'exécute que sur demande.

### `sw-explain` — expliquer un élément

Lancez `/sw-explain FEAT-001` pour obtenir des réponses en lecture seule sur le quoi, le pourquoi et le et-si de n'importe quel élément : état, prochaine étape, ce qui aide, ce qui manque.

## Espace de travail généré

Les spécifications se trouvent dans le répertoire `.specwright/` de votre projet :

```text
your-repo/.specwright/
├── INDEX.md                         # Tableau de travail et prochaines étapes
├── inputs/
│   ├── sources/                     # Matériau importé
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # Carte des sources
│   └── ideas/                       # Notes d'idées
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Spécification, tâches et preuves d'achèvement
│   ├── FEAT-001.card.md             # Résumé de la fonctionnalité
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # Comptes rendus de revue
│   └── diagrams/                    # Diagrammes SVG
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # Contexte pour la prochaine session de l'agent
    ├── generated/                   # Graphes, données et rapports régénérés ; ignoré
    └── run/                         # Fichiers temporaires d'exécution ; ignoré
```

Chaque dossier contient un tableau `INDEX.md` généré. Dans un espace de travail multiprojet, chaque projet
a sa propre arborescence sous `.specwright/projects/<SCOPE>/`. Les références inter-projets, comme
`API:FEAT-003`, suivent les dépendances de build ou les contrats partagés.

## Paramètres

Demandez-le simplement : `make the process light`, `lock the stack` ou `keep the spec local`.
Les paramètres de gouvernance se modifient aussi avec `workspace.py governance set <key> <value>` :

- `depth` : `light` (un critique relit chaque fonctionnalité) ou `full` (constructeur, testeur, ainsi que les angles de vue et les personas dont chaque fonctionnalité a besoin).
- `signoff` : validation nominative `optional` ou `required`.
- `flow` : passations `auto`, `guided` ou `step`.
- `session` : prompts de code `small`, `medium` ou `large`.
- `parallel` : `auto`, `on` ou `off`.

Les points de contrôle des spécifications ont leur propre commande : `checkpoint.py mode --set push|commit|off` (par défaut `push`).

## Structure du projet

```text
specwright/
├── skills/
│   ├── _shared/                     # Runtime Python et références partagés
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   ├── sw-proof/
│   └── sw-explain/
├── commands/                        # Wrappers de commandes slash
├── console/                         # Code source de la console Svelte
├── templates/                       # Modèles de documents
├── hooks/                           # Hooks d'agents
├── docs/                            # Guides et illustrations SVG
├── extras/                          # Ressources supplémentaires, non distribuées
├── tests/                           # Tests de la bibliothèque de skills
├── workshop/
│   ├── tools/                       # Validation, empaquetage et maintenance
│   ├── tests/                       # Tests de runtime et de bout en bout
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
└── Makefile
```

Chaque skill distribué embarque une copie générée de `skills/_shared/`, ce qui lui permet de fonctionner seul.

```sh
make lint        # Formatage, Ruff et validation du dépôt
make test        # Tests du runtime et de la bibliothèque de skills
make console     # Vérification des types et tests de la console (les tests Node 24 tournent dans Docker)
```

## Pour aller plus loin

[Installation](docs/install.md) · [Sécurité](docs/security.md) ·
[Conventions](docs/conventions.md) · [Sources](docs/sources.md) ·
[Glossaire](docs/glossary.md)

Licence MIT. Voir [LICENSE](LICENSE) et [NOTICE](NOTICE).
