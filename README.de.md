<p align="center">
  <img src="logo.svg" alt="Specwright-Logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Spezifikationen, nach denen Ihr Coding-Agent bauen kann, vorher mit Ihnen abgestimmt.</strong><br />
  Sieben Skills für Ihren Coding-Agenten. Alles ist eine Markdown-Datei in Ihrem Repository.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <strong>Deutsch</strong> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <img src="docs/diagrams/how-it-works.svg" alt="So arbeitet Specwright, von links nach rechts: die Idee beschreiben, die Fragen klären, das Feature abnehmen (noch nicht: zurück zur Änderung), die Sitzungen planen, eine Sitzung bauen, die Kriterien prüfen (nicht erfüllt: nächste Sitzung), fertig mit Nachweisen." width="960" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Warum

<p align="center">
  <img src="docs/diagrams/two-ways.svg" alt="Zwei Wege zu bauen. Der übliche: eine Idee als Chatnachricht, der Agent rät die Lücken, das Review findet sie, und die Arbeit dreht eine weitere Runde. Mit Specwright: Die Fragen werden zuerst geklärt, Sie nehmen den genauen Text ab, die Sitzungen werden geplant, der Agent baut eine Sitzung, und der Code wird gegen die Kriterien geprüft." width="820" />
</p>

Ein Coding-Agent baut, was er errät. Ist die Anfrage eine Chatnachricht, werden die Lücken im Code gefüllt, und Sie finden sie im Review. Specwright stellt zuerst die Fragen, schreibt die Antworten in ein Feature mit Akzeptanzkriterien und Aufgaben und bindet Ihre Abnahme an den genauen Text. Ihr Agent baut danach, eine Sitzung nach der anderen, und der Code wird gegen dieselben Kriterien geprüft. Alles bleibt in `.specwright/` in Ihrem Repository, als Markdown zum Lesen, Vergleichen und Committen, und es läuft in Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot und weiteren.

Für eine Korrektur in einer Zeile brauchen Sie es nicht: Fragen Sie einfach Ihren Agenten.

## Installation

```sh
# macOS und Linux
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

Die Installer fragen, welche Agenten eingerichtet werden, standardmäßig für alle Projekte (`--project` / `-Project` für das aktuelle). Erneut ausführen aktualisiert die Skills. Die Skills brauchen Python 3.10+ und Git, ohne Pakete; die Konsole braucht Node 24+. Mehr unter [Installationsoptionen](docs/install.md).

## Anwendungsfälle

Bitten Sie Ihren Coding-Agenten in Ihrem Repository, in eigenen Worten. Die Zeilen unten sind Beispiele; Specwright hält an, sobald eine Entscheidung bei Ihnen liegt.

### Aus einer Idee Features machen

```text
start a spec for the refunds flow
```

Specwright stellt die Fragen, die Ihr Agent sonst raten würde, ein paar auf einmal, und schreibt die Antworten in ein Briefing, dem Sie zustimmen. Dann teilt es die Arbeit in Meilensteine und Features, jedes mit Akzeptanzkriterien und Aufgaben. Sagen Sie `make the process light` für ein kürzeres Gespräch.

### Ändern, was ein bestehendes Repository schon tut

<p align="center">
  <img src="docs/diagrams/existing-repository.svg" alt="In einem bestehenden Repository: Sie fragen nach dem Feature, Specwright liest, was der Code tut, Sie bestätigen, was fertig ist, Specwright schreibt Version 1 und dann die Änderung, und Sie nehmen die Änderung ab." width="720" />
</p>

```text
add partial refunds to the checkout
```

Ändert, korrigiert oder vervollständigt eine Anfrage etwas, das der Code schon tut, liest Specwright zuerst den Code und lässt Sie bestätigen, was fertig ist. Daraus wird Version 1 des Features, und Ihre Anfrage wird eine Änderung darauf, sodass nichts, was heute funktioniert, versehentlich überschrieben wird.

### Genau das abnehmen, was gebaut wird

```text
accept FEAT-001
```

Ihre Abnahme ist an den genauen Text des Features gebunden. Ändert sich später ein Wort, fragt Specwright erneut. Pläne entstehen nur aus abgenommenen Features.

### Etwas ändern, nachdem die Arbeit begonnen hat

<p align="center">
  <img src="docs/diagrams/change-request.svg" alt="Eine Änderung an gebauter Arbeit: Sie fragen nach der Änderung, Specwright öffnet einen Änderungsantrag, Sie nehmen ihn ab, der Coding-Agent baut seine Aufgaben, und Specwright aktualisiert danach den Text des Features." width="820" />
</p>

```text
change FEAT-001: allow refunds up to 30 days
```

Bevor jemand anfängt, wird das Feature direkt bearbeitet, und Sie nehmen es erneut ab. Hat die Arbeit begonnen, wird die Änderung ein Änderungsantrag mit eigenen Aufgaben und eigenem Plan, und das Feature übernimmt den neuen Text, wenn die letzte dieser Aufgaben erledigt ist. Eine Änderung erfasst jedes Feature, das dieselben Worte enthält.

### Die Arbeit an Ihren Coding-Agenten übergeben

```text
plan FEAT-001
```

sw-forge teilt ein abgenommenes Feature in Coding-Sitzungen, jede mit einem Prompt in `plans/prompts/SESSION-1.md`. Geben Sie Ihrem Agenten eine Sitzung nach der anderen. Mehrere Personen können gleichzeitig verschiedene Aufgaben planen, und `session` in den Einstellungen legt fest, wie groß eine Sitzung ist.

### Prüfen, ob die Arbeit fertig ist

```text
verify FEAT-001
```

Prüft den gebauten Code gegen die Kriterien des Features und die Definition of Done, hält die Nachweise fest und bietet an, das Feature laufen zu zeigen.

### Dort weitermachen, wo Sie aufgehört haben, und nach dem Warum fragen

```text
continue
explain FEAT-001
what if we allow 30 days?
```

`continue` liest den gespeicherten Stand und macht dort weiter, wo die Arbeit stand. `explain` beantwortet Was, Warum und Was-wäre-wenn zu jedem Feature, jeder Regel, Aufgabe oder Entscheidung: wo es steht, was fehlt und was eine Änderung erreichen würde. Es ändert nie etwas.

### Ein Bild zeichnen, wenn Sie eines wollen

```text
draw FEAT-001
draw the refund flow as a swimlane in Rail
```

sw-craft zeichnet ein Bild eines Features, einer Gruppe oder von allem, was Sie beschreiben, im Stil Ihres Projekts oder in einem der zehn Stile, den Sie nennen, und prüft es. Es kommt in ein Feature im Entwurf; ein abgenommenes Feature legt es neben den Text. Mit `audience: agents` entscheiden Sie, ob und wo es gespeichert wird. Jedes Bild in diesem README wurde so gezeichnet, im Stil Rail.

### Mit Ihrem Team teilen

```text
open the console
publish FEAT-001 to Jira
```

Die Konsole ist eine lokale Seite unter `http://127.0.0.1:4173`, auf der Ihr Team die Arbeit durchsieht, offene Fragen beantwortet, Features abnimmt und Aufgaben bestätigt. Veröffentlicht wird nach Jira, GitHub oder GitLab nur, wenn Sie es verlangen, nach einem Probelauf, den Sie bestätigen.

### Manuelle Testfälle schreiben

```text
/sw-proof FEAT-001
```

sw-proof schreibt Testfälle für Tester aus einem abgenommenen Feature, für jedes Kriterium, jede Regelgrenze und jeden UI-Zustand, als CSV oder JSON. Es läuft nur, wenn Sie es beim Namen nennen.

### Nur mit Agenten arbeiten

`audience: fusion` (Standard) schreibt für Sie, Ihr Team und den Coding-Agenten. `audience: agents` behält jede Frage und jede Abnahme, schreibt aber weniger für Menschen: keine Konsole, kein Veröffentlichen im Tracker und Bilder nur auf Wunsch.

## Die sieben Skills

Ihre Namen brauchen Sie selten: sw-start leitet Ihre Worte an den richtigen weiter. Direkt rufen Sie einen mit `/sw-start`, `/sw-craft` und so weiter auf.

| Skill | Was er tut |
| --- | --- |
| `sw-start` | Richtet `.specwright/` ein, speichert Ihre Einstellungen, setzt die Arbeit fort (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Importiert Quellen, formt die Idee, teilt sie in Features, schreibt Kriterien und Aufgaben, zeichnet Bilder, führt das Review, setzt Änderungen um. |
| `sw-forge` | Plant Coding-Sitzungen, hält den Fortschritt fest, prüft ein fertiges Feature. |
| `sw-ship` | Veröffentlicht nach Jira, GitHub oder GitLab, nur auf Wunsch, nach einem Probelauf, den Sie bestätigen. |
| `sw-view` | Lokale Konsole: stöbern, Fragen beantworten, abnehmen, Aufgaben bestätigen. |
| `sw-proof` | Manuelle Testfälle (CSV oder JSON) aus abgenommenen Features, nur wenn beim Namen genannt. |
| `sw-explain` | Nur lesende Antworten auf Was, Warum und Was-wäre-wenn zu jedem Element. |

## Arbeitsbereich

```text
your-repo/.specwright/
├── INDEX.md                         # Board und nächste Schritte
├── inputs/                          # Importierte Quellen, Assets, Snapshots
├── analysis/                        # Quellenkarte, Ideen-Briefings, gemeinsame Diagramme
├── design/                          # Das Design-Set des Projekts
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Spezifikation, Aufgaben und Nachweise
│   ├── plans/                       # Sitzungspläne und Prompts
│   ├── review/                      # Review-Protokolle
│   └── diagrams/                    # Die Diagramme des Features
├── records/                         # Offene Fragen, Entscheidungen, Änderungen
└── .metadata/                       # READ-FIRST.md; erzeugte und Laufzeitdateien (ignoriert)
```

Ein Arbeitsbereich mit mehreren Projekten hat je Projekt einen Baum unter `.specwright/projects/<SCOPE>/`; Verweise wie `API:FEAT-003` verbinden sie.

## Einstellungen

Sagen Sie es in eigenen Worten (`make the process light`, `lock the stack`, `keep the spec local`) oder führen Sie `workspace.py governance set <key> <value>` aus:

- `depth`: `light` (ein kürzeres Gespräch) oder `full` (jeder Fragenbereich).
- `flow`: Übergaben `auto`, `guided` oder `step`.
- `session`: Coding-Prompts `small`, `medium` oder `large`.
- `parallel`: `auto`, `on` oder `off`.
- `audience`: `fusion` oder `agents`.

Eine formale Freigabe ist immer optional. Checkpoints der Spezifikation: `checkpoint.py mode --set push|commit|off` (Standard `push`).

[Installation](docs/install.md) · [Sicherheit](docs/security.md) ·
[Konventionen](docs/conventions.md) · [Quellen](docs/sources.md) ·
[Glossar](docs/glossary.md) · [Entwicklung](docs/develop.md) · MIT, siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).
