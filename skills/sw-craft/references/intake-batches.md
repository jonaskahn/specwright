# Batch intake: import everything, learn the picture, keep what was learned

Use for any material beyond a few files, and for every later delivery of material. All of it
is imported, in small batches sized by a **token budget**. Each batch is imported by script,
then **understood** by you (the agent), and what was learned goes into one **material profile**
(`.metadata/material/profile.json`) that every later batch and every future import starts
from. The result is a **rich map** (`analysis/material/MAP.md`), the picture Discover starts
from. Script: `scripts/intake.py` (library: `_shared/scripts/kitlib/material.py`).

## The loop

```text
preflight (whole corpus, scripts, nothing read) → plan (batches under the budget)
  └ per batch: import → template → read every listed file → record
       → a new category or a merge? stop: the owner decides
       → report: new categories, topics, conflicts, gaps, mode
  ...until every batch is done
→ show the map → Discover → review the candidates by topic, usable files first
```

1. `intake.py preflight <folder or files>…` — every file, cheap: type, size, duplicates
   (also against what was imported before), route (`source` read as text, `asset` kept and
   looked at, `hold` with the reason), converter and whether it is installed, estimated
   tokens, and the profile's prediction. Show the totals and every held file with its reason.
2. `intake.py plan <paths>… [--budget N]` — default 40,000 tokens per batch; the owner may set
   another. Learning order: **maps** first (READMEs, indexes, overviews, short top-level
   pages), then a **spread sample** (one file per folder and type, newest first), then the
   **rest** grouped by folder so related files and versions stay together. A file larger than
   the budget is a batch alone (`large`): read its recap and outline first, then the parts
   you need. A later `plan` adds only new and changed files; a changed file at a known path
   becomes the next version of its source (`supersedes`).
3. `intake.py import [--batch N]` — sources through `to_md.py` and `secrets_scan.py`, images
   and design files through `store.py`. A refused file or a secrets hit is held with its
   reason; follow `references/pii-policy.md` for redaction.
4. `intake.py template [--batch N] > batch.json` — the understanding to fill, prefilled with
   the rules' predictions. Read **every** listed file (`read`: the snapshot or the stored
   asset; look at images). Correct every prediction that is wrong; that is how rules learn.
   In the same read, add the cited claims to `claims`. No second pass reads these files.
5. `intake.py record batch.json` — stores it, learns rules, rebuilds the map, reports.
   Exit 1: something waits for the owner. Ask in one message, with the file examples.
6. Repeat with `intake.py next` until it names no batch. Then show the map's summary.

## The understanding JSON

```json
{
  "batch": 3,
  "files": [
    {"id": "SRC-0012", "category": "rules", "topic": "refund-window",
     "tags": ["area:billing", "source:legal"], "quality": "usable",
     "summary": "Refund policy v3: 14 days from delivery, store credit after",
     "terms": ["refund window", "store credit"],
     "entities": [{"name": "Customer", "kind": "actor"}, {"name": "SAP", "kind": "system"}]}
  ],
  "categories": [
    {"name": "supplier-contract", "meaning": "contracts with suppliers and their terms",
     "near": ["rules"]},
    {"action": "merge", "name": "sop", "into": "process", "why": "the same thing"}
  ],
  "topics": [{"slug": "refund-window", "title": "Refund window",
              "summary": "How long a customer has to ask for a refund, and what follows"}],
  "glossary": [{"term": "refund window", "meaning": "days after delivery a refund may be asked",
                "aliases": ["return period"], "ambiguous": true}],
  "trust": [{"source": "legal/", "rank": 1, "why": "signed policies"}],
  "conflicts": [{"topic": "refund-window", "claim": "14 or 30 days",
                 "a": "SRC-0012:L4", "b": "SRC-0007:L9"}],
  "gaps": [{"topic": "refund-window", "missing": "who approves a refund above 500 EUR"}],
  "claims": [{"kind": "number", "topic": "refund window",
              "claim": "Refunds close 14 days after delivery", "citation": "SRC-0012:L4#a1b2"}]
}
```

- `category`: one of `categories_in_use`, or a name you propose in `categories` (with a
  one-line `meaning` and the existing categories it is `near`). Never force a file into a
  category that does not fit; propose one.
- `topic`: what the file is about, as a short slug; reuse an existing topic when it fits.
- `tags`: free, `word` or `key:value` (the same form as feature tags). Use keys the map
  already shows before inventing new ones.
- `quality`: `usable`, `partial` (OCR, lost layout: not evidence until someone looks),
  `index-only` (a map of other material), `unreadable`.
- `summary`: one line, what a reader finds in it. `terms`, `entities`: as written in the file.
- `trust`: rank 1 is most trusted; by folder, system or author, with the reason.
- `conflicts`: two cited spots that disagree, as hints. `gaps`: what the material does not say.
- `claims`: facts for features, written as `references/candidate-contract.md` rows (kind,
  topic, claim of at most 40 words, citation from `cite.py stamp`). Only `usable` files.
  `record` writes them as one raw candidates file for the snapshots they cite. Leave it empty
  in filing mode; `candidates.py assign` then covers the files nobody read.

The map is a picture, **never requirements**: no map fact goes into a feature, no question
is raised from it, and it never sets groups, milestones or the split. Conflict hints become
questions only in Discover, quoting both sources (`record.py q new --raised-from`).

## The owner's decisions on categories

A new category, a merge or a rename is the owner's. Files that need it are held; everything
else in the batch moves on. Ask with the meaning, two example files and the nearest existing
category, then:

    intake.py category confirm <name> [--meaning "<one line>"]
    intake.py category rename <name> --into <better-name>
    intake.py category merge <name> --into <existing>      also for two existing ones
    intake.py category reject <name>                       its files go back to be understood
    intake.py category add <name> --meaning "<one line>"   the owner names one up front

Held files are released at once; a merge re-files earlier files and their rules, so nothing is
read again.

## Learning and filing

Every recorded file teaches rules: its folder, its extension and the words of its name point
to its category, its topic and its tags. Each rule counts how often it was right and wrong.

- **learning** (the start): every file of a batch is read.
- **filing**: two batches in a row added little that is new (under 1 new category, topic,
  term, named thing or tag per 1,000 tokens) and the rules predicted at least 85% of
  categories right. The template then leaves out files the rules are at least 85% sure of
  (category and topic); `record` files them by rule. You read only the rest.
- Back to **learning** when a batch brings much that is new (3 or more per 1,000 tokens) or
  the rules are right less than 70% of the time: a new department, a new kind of document.

The map's Learning table shows each batch's novelty, rule accuracy and how much was filed by
rule, so the owner sees how far the rules can be trusted.

## Later material

New material goes through the same loop: `preflight` and `plan` on the new or the same
folders. Known files are skipped by hash, a changed file is a new version of its source, and
only the delta is imported and understood. After a delta is recorded, check the changed and
new files against the features that cite their sources: a changed fact in an accepted feature is
a change (`record.py change`, `_shared/references/chain.md`, Changes), never a silent edit.
