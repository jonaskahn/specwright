# Rules that fit the app

Read this before you write or change the product's agent files: the opening lines of
`AGENTS.md`, its Limits, and `docs/conventions/`. `foundation.md` says which files there are and
when they are written.

A payment app and a two-week prototype need different rules. A rule with no reason in this app
costs the reader time and hides the ones that matter, so leave it out.

## 1. Collect the facts

`foundation.py draft` writes `foundation/notes.md` beside FEAT-000 (`kitlib/appnotes.py`). Fill
its Facts first:

| Fact | Read it from | What it changes |
| --- | --- | --- |
| What it does, and for whom | the agreed brief | the opening lines, the names in the examples |
| Kind of software | the stack, the code | which rules exist at all |
| What a mistake costs | the brief, or the owner | how strict the rules on checks, money and tests are |
| Sensitive data | the brief | rules on access, logs and what leaves the server |
| How long it lives, who keeps it | the owner | how many rules, and how much structure |
| Versions | the stack, the package files | which pages you read, which code you show |

- Read the brief, the stack and the code before you ask. `foundation.py questions` lists under
  `facts` what is known and what is still open. Ask that only when the brief has no answer;
  save the answer with `foundation.py set --fact cost="..."` (keys: `purpose`, `kind`, `cost`,
  `data`, `life`, `versions`).
- No answer: write "not known" and use the normal rule. Never write that the app handles
  payments because it looks like a shop.

## 2. Sort each rule

| Group | Rules | When |
| --- | --- | --- |
| Always | names, errors, checks where outside data enters, no comments, tests for behavior | every project |
| When it fits | design principles, caching, parallel work, money, access to rows, accessibility | a fact or the framework asks for it |
| Never | a rule the formatter or linter enforces; a feature the chosen version lacks; a rule with no place in this app | left out |

The same rule in four apps:

| Rule | Shop that pays refunds | Two-week prototype | Command-line tool | Public library |
| --- | --- | --- | --- | --- |
| Money in whole cents | yes | only when it handles money | no | no |
| Paid once when sent twice | yes, the database refuses it | no | no | no |
| Depend on an interface | for the bank only | no | no | where users bring their own part |
| Doc comments | no | no | no | yes, by turning on the lint rule that asks for them |
| Accessibility | yes | labels and keyboard | clear text and exit codes | no user interface, so no |
| Rules in one file | 20 to 35 | 8 to 15 | 10 to 20 | 15 to 30 |

No fact switches these off: checks where outside data enters, protection of data, security, and
accessibility when there is a user interface. A prototype gets fewer rules, never unsafe ones.

### Several frameworks

`stack.py detect` lists every framework and library it knows with its own version. They fall
into three groups:

| Group | Examples | Gets |
| --- | --- | --- |
| Main framework | Next.js, FastAPI, Spring Boot, Flutter | its own file, always |
| Shapes how much of the code is written | Prisma, SQLAlchemy, Tailwind CSS, TanStack Query | its own file, when the owner picks it |
| Small or hidden | Zod, date-fns, a logger | no file; at most one rule in the file of the language or the main framework |

- With something from the second group, `foundation.py questions` asks which ones get their own
  rules, with a pick. Save it with `set --rules-for prisma,tailwind` or `--rules-for none`.
- Two frameworks for the same job, such as Vue and Next.js: it asks which one is for new code
  (`set --main next`). The other gets one line under Limits: change it only where the request
  needs it, and write new code with the main one.
- One rule stands in one file: a rule for all code in the language file, a rule for one framework
  in its own. When two of them pull apart, the main framework wins and its file says so.
- With several projects, each has its own list and its own answer (`--layer`).

## 3. Say which rule wins

`AGENTS.md` opens with two to four short sentences: who uses the app and for what, what a mistake
costs, who keeps it. Write them from the facts, in plain words, without a name or an ID from the
spec. Then one line gives the order for a conflict. The normal order is "correct and safe, then
simple, then short". A prototype may say "working today, then simple". Safety never leaves the
first place when a mistake costs money or shows private data.

## 4. Keep the reason

Each rule that a fact added, changed or left out gets a row in the notes: the rule, the decision,
the fact. `foundation.py repo-check --feat FEAT-000` fails while a fact has no answer or a rule
has no reason. When a fact changes later ("we now take payments"), change that row's rules and
nothing else.
