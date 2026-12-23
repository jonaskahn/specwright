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
  <img src="docs/diagrams/how-it-works.svg" alt="Comment fonctionne Specwright, de gauche à droite : décrire l'idée, régler les questions, valider la fonctionnalité (pas encore : retour à la modification), planifier les sessions, construire une session, vérifier les critères (non atteints : session suivante), terminé avec les preuves." width="960" />
</p>

## Démo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Pourquoi

<p align="center">
  <img src="docs/diagrams/two-ways.svg" alt="Deux façons de construire. La façon habituelle : une idée dans un message de chat, l'agent devine les manques, la revue les trouve, et le travail refait un tour. Avec Specwright : les questions sont réglées d'abord, vous validez le texte exact, les sessions sont planifiées, l'agent construit une session, et le code est vérifié par rapport aux critères." width="820" />
</p>

Un agent de code construit ce qu'il devine. Quand la demande est un message de chat, les manques sont comblés dans le code et vous les trouvez en revue. Specwright pose d'abord les questions, écrit les réponses dans une fonctionnalité avec ses critères d'acceptation et ses tâches, et lie votre validation au texte exact. Votre agent construit à partir de là, une session à la fois, et le code est vérifié avec les mêmes critères. Tout reste dans `.specwright/` dans votre dépôt, en Markdown que vous pouvez lire, comparer et committer, et cela fonctionne dans Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot et d'autres.

Inutile pour une correction d'une ligne : demandez-la directement à votre agent.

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
# Skills CLI (Node)
npx skills add jonaskahn/specwright -g
```

Les installateurs demandent quels agents configurer, pour tous les projets par défaut (`--project` / `-Project` pour le projet courant). Relancez-les pour mettre les skills à jour. Les skills demandent Python 3.10+ et Git, sans paquet ; la console demande Node 24+. Plus de détails dans les [options d'installation](docs/install.md).

## Cas d'usage

Demandez à votre agent de code dans votre dépôt, avec vos propres mots. Les lignes ci-dessous sont des exemples ; Specwright s'arrête dès qu'une décision vous revient.

### Transformer une idée en fonctionnalités

```text
start a spec for the refunds flow
```

Specwright pose les questions que votre agent devinerait sinon, quelques-unes à la fois, et écrit les réponses dans un brief que vous approuvez. Puis il découpe le travail en jalons et en fonctionnalités, chacune avec ses critères d'acceptation et ses tâches. Dites `make the process light` pour une conversation plus courte.

### Changer ce que fait déjà un dépôt existant

<p align="center">
  <img src="docs/diagrams/existing-repository.svg" alt="Dans un dépôt existant : vous demandez la fonctionnalité, Specwright lit ce que fait le code, vous confirmez ce qui est fait, Specwright écrit la version 1 puis le changement, et vous validez le changement." width="720" />
</p>

```text
add partial refunds to the checkout
```

Quand une demande change, corrige ou complète ce que le code fait déjà, Specwright lit d'abord le code et vous demande de confirmer ce qui est fait. Cela devient la version 1 de la fonctionnalité, et votre demande devient un changement par-dessus, pour que rien de ce qui marche aujourd'hui ne soit écrasé par accident.

### Valider exactement ce qui sera construit

```text
accept FEAT-001
```

Votre validation est liée au texte exact de la fonctionnalité. Changez un mot plus tard et Specwright vous redemande. Les plans ne sont écrits qu'à partir de fonctionnalités validées.

### Changer quelque chose une fois le travail commencé

<p align="center">
  <img src="docs/diagrams/change-request.svg" alt="Un changement sur un travail construit : vous demandez le changement, Specwright ouvre une demande de changement, vous la validez, l'agent de code construit ses tâches, puis Specwright met à jour le texte de la fonctionnalité." width="820" />
</p>

```text
change FEAT-001: allow refunds up to 30 days
```

Avant que quiconque commence, la fonctionnalité est modifiée sur place et vous la validez à nouveau. Une fois le travail commencé, le changement devient une seule demande de changement avec ses propres tâches et son plan, et la fonctionnalité prend le nouveau texte quand la dernière de ces tâches est terminée. Un changement couvre toutes les fonctionnalités qui disent les mêmes mots.

### Confier le travail à votre agent de code

```text
plan FEAT-001
```

sw-forge découpe une fonctionnalité validée en sessions de code, chacune avec un prompt dans `plans/prompts/SESSION-1.md`. Donnez une session à la fois à votre agent. Plusieurs personnes peuvent planifier des tâches différentes en même temps, et `session` dans les réglages fixe la taille d'une session.

### Vérifier que le travail est terminé

```text
verify FEAT-001
```

Vérifie le code construit par rapport aux critères de la fonctionnalité et à la Definition of Done, enregistre les preuves et propose de montrer la fonctionnalité en marche.

### Reprendre là où vous vous êtes arrêté, et demander pourquoi

```text
continue
explain FEAT-001
what if we allow 30 days?
```

`continue` lit l'état enregistré et reprend là où le travail s'est arrêté. `explain` répond au quoi, au pourquoi et au et si de toute fonctionnalité, règle, tâche ou décision : où elle en est, ce qui manque et ce qu'un changement toucherait. Il ne modifie jamais rien.

### Dessiner une image quand vous en voulez une

```text
draw FEAT-001
draw the refund flow as a swimlane in Rail
```

sw-craft dessine une image d'une fonctionnalité, d'un groupe ou de tout ce que vous décrivez, dans le style de votre projet ou dans l'un des dix que vous nommez, et la vérifie. Elle va dans une fonctionnalité en brouillon ; une fonctionnalité validée la garde à côté du texte. Avec `audience: agents`, vous choisissez si et où l'enregistrer. Chaque image de ce README a été dessinée ainsi, dans le style Rail.

### Partager avec votre équipe

```text
open the console
publish FEAT-001 to Jira
```

La console est une page locale sur `http://127.0.0.1:4173` où votre équipe parcourt le travail, répond aux questions ouvertes, valide les fonctionnalités et confirme les tâches. La publication vers Jira, GitHub ou GitLab n'a lieu que sur votre demande, après un essai à blanc que vous confirmez.

### Écrire des cas de test manuels

```text
/sw-proof FEAT-001
```

sw-proof écrit des cas de test pour les testeurs à partir d'une fonctionnalité validée, couvrant chaque critère, chaque limite de règle et chaque état d'interface, en CSV ou JSON. Il ne s'exécute que si vous le nommez.

### Travailler seulement avec des agents

`audience: fusion` (par défaut) écrit pour vous, votre équipe et l'agent de code. `audience: agents` garde chaque question et chaque validation mais écrit moins pour les personnes : pas de console, pas de publication dans le tracker, et des images seulement sur demande.

## Les sept skills

Vous avez rarement besoin de leurs noms : sw-start envoie vos mots au bon. Appelez-en un directement avec `/sw-start`, `/sw-craft`, etc.

| Skill | Ce qu'elle fait |
| --- | --- |
| `sw-start` | Prépare `.specwright/`, enregistre vos réglages, reprend le travail (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Importe les sources, met l'idée en forme, la découpe en fonctionnalités, écrit critères et tâches, dessine des images, mène la revue, applique les changements. |
| `sw-forge` | Planifie les sessions de code, enregistre l'avancement, vérifie une fonctionnalité terminée. |
| `sw-ship` | Publie dans Jira, GitHub ou GitLab, seulement sur demande, après un essai à blanc que vous confirmez. |
| `sw-view` | Console locale : parcourir, répondre aux questions, valider, confirmer les tâches. |
| `sw-proof` | Cas de test manuels (CSV ou JSON) à partir des fonctionnalités validées, seulement si on le nomme. |
| `sw-explain` | Réponses en lecture seule sur le quoi, le pourquoi et le et si de n'importe quel élément. |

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
