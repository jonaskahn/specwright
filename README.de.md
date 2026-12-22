<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Aus Ideen werden abgenommene Spezifikationen, Aufgaben und Umsetzungspläne.</strong><br />
  Sieben Skills für Coding-Agenten. Die Arbeit liegt in Dateien, die Sie lesen, vergleichen und committen können.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <strong>Deutsch</strong> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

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
# Skills CLI (benötigt Node)
npx skills add jonaskahn/specwright -g
```

Die Installationsskripte fragen, für welche Agenten installiert werden soll, und gelten standardmäßig für alle Projekte.
Mit `--project` / `-Project` installieren Sie nur für das aktuelle Projekt. Zum Aktualisieren einfach erneut ausführen.

**Voraussetzungen:** Python 3.10+ und Git; es wird nur die Python-Standardbibliothek verwendet. Die lokale Konsole
braucht Node 24+. Die Installationsskripte selbst benötigen weder Python noch Node.
Zum Festlegen bestimmter Versionen und für die Claude-Code-Plugins siehe die [Installationsoptionen](docs/install.md).

## Verwendung

Sagen Sie Ihrem Coding-Agenten in Ihrem Repository:

```text
start a spec for the refunds flow
```

Specwright legt `.specwright/` an, fragt nach Umfang und Arbeitsweise
und führt Sie dann durch Ziel, Aufteilung in Features, Spezifikationen und Aufgaben.
Ziel, Aufteilung und Features nehmen Sie ab; die Aufgaben bestätigen Sie vor der Planung.

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Beispielgespräch von der Erstattungsidee bis zu abgenommenen Features" width="920" />
</p>

Schreiben Sie einfach weiter oder nutzen Sie `/sw-start`, `/sw-craft` und die übrigen Skill-Namen:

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

Sobald der Plan steht, geben Sie `plans/prompts/SESSION-1.md` an Ihren Coding-Agenten.
Führen Sie immer nur einen Session-Prompt aus; jeder enthält Prüfungen und Befehle zum Festhalten des Fortschritts.
Nach der Umsetzung prüfen Sie mit `verify FEAT-001` die Nachweise für den Abschluss.

## So funktioniert es

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Feature-Lebenszyklus: Ausarbeitung, Spezifikation, Abnahme, Planung und optionale Veröffentlichung" width="920" />
</p>

- **Features** legen Ergebnisse, Akzeptanzkriterien, Regeln und Randbedingungen fest.
- **Aufgaben (Tasks)** verknüpfen die Umsetzungsarbeit mit den Akzeptanzkriterien.
- **Pläne (Plans)** nennen Dateien, Änderungen, Prüfungen und Coding-Prompts in Sitzungsgröße.
- **Gruppen (Groups)** ordnen zusammengehörige Features; **Meilensteine (Milestones)** bestimmen die Lieferreihenfolge; **Tags** kennzeichnen Arbeit.
- **Abnahmen** sind an den genauen Inhalt gebunden. Änderungen können eine erneute Abnahme erfordern.
- **Abschluss** setzt dokumentierte Prüfergebnisse und eine Verifikation gegen die Definition of Done voraus.

Features schreiten unabhängig voneinander voran. Specwright schreibt Spezifikationen und Pläne;
Ihr Coding-Agent setzt sie um und führt die Prüfungen aus. Die Veröffentlichung im Tracker ist optional
und erfordert eine ausdrückliche Anfrage, einen Probelauf und eine erneute Bestätigung.

### `sw-start` — einrichten und fortsetzen

Legt den Arbeitsbereich an, liest den gespeicherten Stand und leitet Anfragen weiter. Damit legen Sie den Stack fest,
ordnen Projekte und Meilensteine oder setzen ein bestimmtes Feature fort. `continue` bringt den aktuellen Umfang voran;
`resume REF:FEAT-004` zielt auf genau dieses Element.

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="Ein bestimmtes Feature aus dem gespeicherten Stand fortsetzen" width="920" />
</p>

### `sw-craft` — die Arbeit definieren

Importiert Quellmaterial, analysiert bestehendes Verhalten, klärt das Ziel und teilt den Umfang in Features auf.
Schreibt Akzeptanzkriterien, Regeln, Diagramme und Aufgaben und holt dann Ihre Abnahme ein.
Offene Fragen bleiben sichtbar; das vollständige Review bezieht unabhängige Reviewer ein.

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="Das bestehende Erstattungsverhalten analysieren, bevor Änderungen spezifiziert werden" width="920" />
</p>

### `sw-forge` — planen und verifizieren

Macht aus abgenommenen Features und bestätigten Aufgaben dateigenaue Pläne und `SESSION-n.md`-Prompts.
Hält den Umsetzungsfortschritt fest und verifiziert die Abschlussnachweise.
Bitten Sie um `plan FEAT-001` und nach den Coding-Sessions um `verify FEAT-001`.

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="Den Stack bestätigen und einen Umsetzungsplan mit Session-Prompts erzeugen" width="920" />
</p>

### `sw-ship` — im Tracker veröffentlichen

Veröffentlicht auf Anfrage abgenommene Features und Aufgaben in Jira, GitHub oder GitLab.
Wählen Sie Features, Aufgaben oder beides, prüfen Sie die vorgeschlagenen Änderungen und bestätigen Sie dann die Veröffentlichung.

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="Den Probelauf einer Veröffentlichung prüfen und bestätigen" width="920" />
</p>

### `sw-view` — ansehen und entscheiden

Mit `open the console` öffnen Sie eine lokale Weboberfläche unter `http://127.0.0.1:4173`.
Dort sehen Sie Arbeit, Abhängigkeiten und Nachverfolgbarkeit, beantworten Fragen, nehmen Features ab und bestätigen Aufgaben.
Die Aktionen unterliegen denselben Prüfregeln wie die Skripte der Agenten, und die Daten aktualisieren sich, während die Agenten arbeiten.

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="Die lokale Konsole mit den aktuellen Daten des Arbeitsbereichs starten" width="920" />
</p>

### `sw-proof` — manuelle Tests erzeugen

Mit `/sw-proof FEAT-001` oder `/sw-proof refunds` erzeugen Sie aus abgenommenen Features manuelle Testfälle.
Die Ausgabe ist CSV oder JSON; Kriterienabdeckung und Lücken zeigt die Konsole an. Dieser Skill läuft nur auf Anfrage.

### `sw-explain` — Fragen zu einem Element beantworten

Mit `/sw-explain FEAT-001` erhalten Sie Antworten zu Was, Warum und Was-wäre-wenn für jedes Element, ohne dass etwas geändert wird: Stand, nächster Schritt, was hilft, was fehlt.

## Erzeugter Arbeitsbereich

Die Spezifikationen liegen im Verzeichnis `.specwright/` Ihres Projekts:

```text
your-repo/.specwright/
├── INDEX.md                         # Arbeitsboard und nächste Schritte
├── inputs/
│   ├── sources/                     # Importiertes Material
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # Quellenübersicht
│   └── ideas/                       # Ideen-Briefings
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Spezifikation, Aufgaben und Abschlussnachweise
│   ├── FEAT-001.card.md             # Feature-Zusammenfassung
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # Review-Protokolle
│   └── diagrams/                    # SVG-Diagramme
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # Kontext für die nächste Agenten-Session
    ├── generated/                   # Neu erzeugte Graphen, Daten und Berichte; ignoriert
    └── run/                         # Temporäre Laufzeitdateien; ignoriert
```

In den Ordnern liegen generierte `INDEX.md`-Boards. In einem Arbeitsbereich mit mehreren Projekten hat jedes Projekt
seinen eigenen Baum unter `.specwright/projects/<SCOPE>/`. Projektübergreifende Verweise wie
`API:FEAT-003` verfolgen Build-Abhängigkeiten oder gemeinsame Verträge.

## Einstellungen

Sagen Sie es einfach in Ihren Worten: `make the process light`, `lock the stack` oder `keep the spec local`.
Die Governance-Einstellungen lassen sich auch mit `workspace.py governance set <key> <value>` ändern:

- `depth`: `light` (ein Kritiker prüft jedes Feature) oder `full` (Builder, Tester sowie die Blickwinkel und Personas, die jedes Feature braucht).
- `signoff`: namentliche Abnahme, `optional` oder `required`.
- `flow`: Übergaben `auto`, `guided` oder `step`.
- `session`: Größe der Coding-Prompts `small`, `medium` oder `large`.
- `parallel`: `auto`, `on` oder `off`.

Die Checkpoints der Spezifikation haben einen eigenen Befehl: `checkpoint.py mode --set push|commit|off` (Standard `push`).

## Projektstruktur

```text
specwright/
├── skills/
│   ├── _shared/                     # Gemeinsame Python-Laufzeit und Referenzen
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   ├── sw-proof/
│   └── sw-explain/
├── commands/                        # Wrapper für Slash-Befehle
├── console/                         # Svelte-Quellcode der Konsole
├── templates/                       # Dokumentvorlagen
├── hooks/                           # Agenten-Hooks
├── docs/                            # Anleitungen und SVG-Illustrationen
├── extras/                          # Zusätzliche, nicht ausgelieferte Ressourcen
├── tests/                           # Tests der Skill-Bibliothek
├── workshop/
│   ├── tools/                       # Validierung, Paketierung und Wartung
│   ├── tests/                       # Laufzeit- und End-to-End-Tests
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
└── Makefile
```

Jeder ausgelieferte Skill enthält eine generierte Kopie von `skills/_shared/` und läuft damit eigenständig.

```sh
make lint        # Formatierung, Ruff und Repository-Validierung
make test        # Laufzeit- und Skill-Bibliothekstests
make console     # Typprüfung und Tests der Konsole (Node-24-Tests laufen in Docker)
```

## Weiteres

[Installation](docs/install.md) · [Sicherheit](docs/security.md) ·
[Konventionen](docs/conventions.md) · [Quellen](docs/sources.md) ·
[Glossar](docs/glossary.md)

MIT-Lizenz. Siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).
