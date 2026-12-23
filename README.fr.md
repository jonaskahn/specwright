<p align="center">
  <img src="logo.svg" alt="Logo de Specwright" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Des spécifications dont votre agent peut se servir pour construire, validées avec vous d'abord.</strong><br />
  Sept skills pour votre agent de code. Tout est un fichier Markdown dans votre dépôt.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <strong>Français</strong> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="Deux façons de construire. La façon habituelle : idée, réunions et chat, un ticket, l'agent devine, la revue trouve les manques, reprise depuis le ticket. Avec Specwright : idée, une conversation qui règle les questions, une fonctionnalité que vous validez, des tâches, des plans de session, l'agent construit et le résultat est vérifié par rapport aux critères." width="920" />
</p>

## Démo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Pourquoi

- **Un agent de code construit ce qu'il devine.** Quand la demande est un message de chat, les manques se comblent dans le code, et vous les découvrez en revue.
- **Une spécification qui vit dans un chat disparaît le lendemain.** La session suivante, ou la personne suivante, repart de zéro.
- **Personne ne sait ce qui a été convenu.** Un ticket dit ce que quelqu'un voulait, pas ce que vous avez validé.

Specwright pose d'abord les questions, écrit les réponses dans une fonctionnalité avec ses critères d'acceptation et ses tâches, et lie votre validation au texte exact. Votre agent construit à partir de là, une session à la fois, et le travail est vérifié avec les mêmes critères.

## Quand l'utiliser

| Vous avez | Specwright vous donne |
| --- | --- |
| Une nouvelle idée de produit | Une courte conversation, un brief que vous approuvez, des fonctionnalités réparties en jalons |
| Une fonctionnalité à ajouter à un dépôt existant | Ce que fait le code aujourd'hui, puis le changement sous forme de fonctionnalité |
| Une modification de quelque chose de déjà construit | Une demande de changement sur la même fonctionnalité, avec ses propres tâches |
| Du travail à confier à des agents de code | Des plans de session et des prompts, chacun avec ses vérifications |
| Une équipe sur Jira, GitHub ou GitLab | Les fonctionnalités et tâches validées, publiées seulement sur demande |

Inutile pour une correction d'une ligne : demandez-la directement à votre agent.

## Où ça tourne

- **Dans votre dépôt,** dans `.specwright/`. Du Markdown simple que vous lisez, comparez et committez.
- **Dans votre agent de code :** Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot et d'autres ; l'installateur demande lesquels.
- **Sur votre machine :** la console est une page locale, et le kit n'écrit dans Jira, GitHub ou GitLab que lorsque vous publiez.

## Comment

### Installation

```sh
# macOS et Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# Skills CLI (Node)
npx skills add jonaskahn/specwright -g
```

Les installateurs demandent quels agents configurer, pour tous les projets par défaut (`--project` / `-Project` pour le projet courant). Relancez-les pour mettre les skills à jour. Les skills demandent Python 3.10+ et Git, sans paquet ; la console demande Node 24+. Plus de détails dans les [options d'installation](docs/install.md).

### Démarrer

Dans votre dépôt, demandez à votre agent de code :

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Exemple de conversation, d'une idée de remboursement à des fonctionnalités validées" width="920" />
</p>

### Au quotidien

Continuez à parler normalement, ou appelez une skill par son nom (`/sw-start`, `/sw-craft`, …) :

| Vous dites | Ce qui se passe |
| --- | --- |
| `continue` | Reprend là où le travail s'est arrêté et s'arrête de nouveau pour vos décisions |
| `accept FEAT-001` | Lie votre validation au texte exact ; une modification ultérieure redemande |
| `change FEAT-001: allow refunds up to 30 days` | Modifie sur place, ou ouvre une demande de changement si le travail a commencé |
| `draw FEAT-001` | Un diagramme de la fonctionnalité, dans le style de votre projet |
| `explain FEAT-001` | Où elle en est, ce qui manque, ce qu'un changement toucherait |
| `plan FEAT-001` | Des sessions de code, chacune avec un prompt pour votre agent |
| `verify FEAT-001` | Vérifie le code construit par rapport à la définition de terminé |
| `open the console` | Une page locale pour parcourir, répondre aux questions et valider |
| `publish FEAT-001 to Jira` | D'abord un essai à blanc, puis la publication que vous confirmez |

Quand un plan est prêt, donnez `plans/prompts/SESSION-1.md` à votre agent, une session à la fois. Lancez `verify FEAT-001` quand le code est terminé.

### Pour des personnes ou pour des agents

`audience: fusion` (par défaut) écrit pour vous, votre équipe et l'agent. `audience: agents` garde chaque question et chaque validation, et écrit moins pour les personnes : pas de console, pas de publication dans le tracker, et des diagrammes seulement sur demande.

## Les sept skills

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Cycle de vie d'une fonctionnalité : cadrage, spécification, validation, planification et publication facultative" width="920" />
</p>

| Skill | Ce qu'elle fait |
| --- | --- |
| `sw-start` | Prépare `.specwright/`, enregistre vos réglages, reprend le travail (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Importe les sources, met l'idée en forme, la découpe en fonctionnalités, écrit critères et tâches, dessine des diagrammes, mène la revue. |
| `sw-forge` | Planifie la prochaine session de code, enregistre l'avancement, vérifie l'achèvement. |
| `sw-ship` | Publie dans Jira, GitHub ou GitLab, seulement sur demande, après un essai à blanc que vous confirmez. |
| `sw-view` | Console locale sur `http://127.0.0.1:4173` : parcourir, répondre aux questions, valider, confirmer les tâches. |
| `sw-proof` | Cas de test manuels (CSV ou JSON) à partir des fonctionnalités validées, seulement sur demande. |
| `sw-explain` | Réponses en lecture seule sur le quoi, le pourquoi et le et si de n'importe quel élément : état, prochaine étape, ce qui manque. |

## Espace de travail

```text
your-repo/.specwright/
├── INDEX.md                         # Tableau et prochaines étapes
├── inputs/                          # Sources, ressources et instantanés importés
├── analysis/                        # Carte des sources, briefs d'idées, diagrammes partagés
├── design/                          # Le jeu de design du projet
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Spécification, tâches et preuves
│   ├── plans/                       # Plans de session et prompts
│   ├── review/                      # Comptes rendus de revue
│   └── diagrams/                    # Les diagrammes de la fonctionnalité
├── records/                         # Questions ouvertes, décisions, changements
└── .metadata/                       # READ-FIRST.md ; fichiers générés et d'exécution (ignorés)
```

Un espace à plusieurs projets garde une arborescence par projet dans `.specwright/projects/<SCOPE>/` ; des références comme `API:FEAT-003` les relient.

## Réglages

Dites-le avec vos mots (`make the process light`, `lock the stack`, `keep the spec local`) ou lancez `workspace.py governance set <key> <value>` :

- `depth`: `light` (une conversation plus courte) ou `full` (chaque domaine de questions).
- `flow`: passages de relais `auto`, `guided` ou `step`.
- `session`: prompts de code `small`, `medium` ou `large`.
- `parallel`: `auto`, `on` ou `off`.
- `audience`: `fusion` ou `agents`.

La signature formelle est toujours facultative. Points de contrôle de la spécification : `checkpoint.py mode --set push|commit|off` (par défaut `push`).

[Installation](docs/install.md) · [Sécurité](docs/security.md) ·
[Conventions](docs/conventions.md) · [Sources](docs/sources.md) ·
[Glossaire](docs/glossary.md) · [Développement](docs/develop.md) · MIT, voir [LICENSE](LICENSE) et [NOTICE](NOTICE).
