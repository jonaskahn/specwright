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
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="Zwei Wege zu bauen. Der übliche: Idee, Meetings und Chat, ein Ticket, der Agent rät, das Review findet die Lücken, Nacharbeit ab dem Ticket. Mit Specwright: Idee, ein Gespräch, das die Fragen klärt, ein Feature, das Sie abnehmen, Aufgaben, Sitzungspläne, der Agent baut und wird gegen die Kriterien geprüft." width="920" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Warum

- **Ein Coding-Agent baut, was er errät.** Ist die Anfrage eine Chatnachricht, werden die Lücken im Code gefüllt, und Sie finden sie im Review.
- **Eine Spezifikation im Chat ist morgen weg.** Die nächste Sitzung oder die nächste Person fängt von vorn an.
- **Niemand weiß, was vereinbart wurde.** Ein Ticket sagt, was jemand wollte, nicht, was Sie abgenommen haben.

Specwright stellt zuerst die Fragen, schreibt die Antworten in ein Feature mit Akzeptanzkriterien und Aufgaben und bindet Ihre Abnahme an den genauen Text. Ihr Agent baut danach, eine Sitzung nach der anderen, und die Arbeit wird gegen dieselben Kriterien geprüft.

## Wann es passt

| Sie haben | Specwright liefert |
| --- | --- |
| Eine neue Produktidee | Ein kurzes Gespräch, ein Briefing, dem Sie zustimmen, und Features nach Meilensteinen |
| Ein Feature für ein bestehendes Repository | Was der Code heute tut, dann die Änderung als Feature |
| Eine Änderung an etwas bereits Gebautem | Einen Änderungsantrag am selben Feature, mit eigenen Aufgaben |
| Arbeit, die an Coding-Agenten geht | Sitzungspläne und Prompts, jeder mit eigenen Prüfungen |
| Ein Team mit Jira, GitHub oder GitLab | Die abgenommenen Features und Aufgaben, veröffentlicht nur auf Ihren Wunsch |

Für eine Korrektur in einer Zeile brauchen Sie es nicht: Fragen Sie einfach Ihren Agenten.

## Wo es läuft

- **In Ihrem Repository,** in `.specwright/`. Schlichtes Markdown zum Lesen, Vergleichen und Committen.
- **In Ihrem Coding-Agenten:** Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot und weitere; der Installer fragt, welche.
- **Auf Ihrem Rechner:** Die Konsole ist eine lokale Seite, und das Kit schreibt nur nach Jira, GitHub oder GitLab, wenn Sie veröffentlichen.

## Wie

### Installation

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

### Loslegen

Bitten Sie in Ihrem Repository Ihren Coding-Agenten:

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Beispielgespräch von einer Erstattungsidee bis zu abgenommenen Features" width="920" />
</p>

### Im Alltag

Sprechen Sie einfach weiter oder rufen Sie einen Skill beim Namen (`/sw-start`, `/sw-craft`, …):

| Sie sagen | Was passiert |
| --- | --- |
| `continue` | Macht dort weiter, wo die Arbeit stand, und hält für Ihre Entscheidungen wieder an |
| `accept FEAT-001` | Bindet Ihre Abnahme an den genauen Text; eine spätere Änderung fragt erneut |
| `change FEAT-001: allow refunds up to 30 days` | Ändert direkt, oder öffnet einen Änderungsantrag, sobald die Arbeit begonnen hat |
| `draw FEAT-001` | Ein Diagramm des Features im Stil Ihres Projekts |
| `explain FEAT-001` | Wo es steht, was fehlt und was eine Änderung erreichen würde |
| `plan FEAT-001` | Coding-Sitzungen, jede mit einem Prompt für Ihren Agenten |
| `verify FEAT-001` | Prüft den gebauten Code gegen die Definition of Done |
| `open the console` | Eine lokale Seite zum Stöbern, Beantworten von Fragen und Abnehmen |
| `publish FEAT-001 to Jira` | Zuerst ein Probelauf, dann die Veröffentlichung, die Sie bestätigen |

Ist ein Plan fertig, geben Sie `plans/prompts/SESSION-1.md` Ihrem Agenten, eine Sitzung nach der anderen. Führen Sie `verify FEAT-001` aus, wenn der Code fertig ist.

### Für Menschen oder für Agenten

`audience: fusion` (Standard) schreibt für Sie, Ihr Team und den Agenten. `audience: agents` behält jede Frage und jede Abnahme und schreibt weniger für Menschen: keine Konsole, kein Veröffentlichen im Tracker und Diagramme nur, wenn Sie danach fragen.

## Die sieben Skills

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Lebenszyklus eines Features von Formung und Spezifikation über Abnahme und Planung bis zur optionalen Veröffentlichung" width="920" />
</p>

| Skill | Was er tut |
| --- | --- |
| `sw-start` | Richtet `.specwright/` ein, speichert Ihre Einstellungen, setzt die Arbeit fort (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Importiert Quellen, formt die Idee, teilt sie in Features, schreibt Kriterien und Aufgaben, zeichnet Diagramme, führt das Review. |
| `sw-forge` | Plant die nächste Coding-Sitzung, hält den Fortschritt fest, prüft den Abschluss. |
| `sw-ship` | Veröffentlicht nach Jira, GitHub oder GitLab, nur auf Wunsch, nach einem Probelauf, den Sie bestätigen. |
| `sw-view` | Lokale Konsole unter `http://127.0.0.1:4173`: stöbern, Fragen beantworten, abnehmen, Aufgaben bestätigen. |
| `sw-proof` | Manuelle Testfälle (CSV oder JSON) aus abgenommenen Features, nur auf Wunsch. |
| `sw-explain` | Nur lesende Antworten auf Was, Warum und Was-wäre-wenn zu jedem Element: Stand, nächster Schritt, was fehlt. |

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
