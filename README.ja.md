<p align="center">
  <img src="logo.svg" alt="Specwright のロゴ" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>先にあなたと合意してから、コーディングエージェントが実装に使える仕様。</strong><br />
  コーディングエージェント向けの7つのスキル。すべてリポジトリ内の Markdown ファイルです。
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <strong>日本語</strong> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <img src="docs/diagrams/how-it-works.svg" alt="Specwright の流れ、左から右へ：アイデアを伝える、質問を解決する、機能を承認する（まだなら変更に戻る）、セッションを計画する、1セッションを実装する、基準を確認する（満たさなければ次のセッションへ）、根拠付きで完了。" width="960" />
</p>

## デモ

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## なぜ使うのか

<p align="center">
  <img src="docs/diagrams/two-ways.svg" alt="2つの作り方。いつものやり方：アイデアはチャットの一文、エージェントが抜けを推測し、レビューで見つかり、作業がもう一周する。Specwright では：先に質問を解決し、あなたが正確な文面を承認し、セッションを計画し、エージェントが1セッションを実装し、コードを基準で確認する。" width="820" />
</p>

コーディングエージェントは推測したものを作ります。依頼がチャットの一文だと、抜けはコードの中で埋められ、レビューで初めて見つかります。Specwright は先に質問し、その答えを受け入れ基準とタスクを持つ機能に書き、あなたの承認をその正確な文面に結び付けます。エージェントはそれをもとに1セッションずつ実装し、コードは同じ基準で確認されます。すべてはリポジトリの `.specwright/` に、読んで、差分を見て、コミットできる Markdown として残り、Claude Code、Codex、Cursor、Gemini CLI、GitHub Copilot などで使えます。

1行の修正なら不要です。エージェントに直接頼んでください。

## インストール

```sh
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# Skills CLI（Node）
npx skills add jonaskahn/specwright -g
```

インストーラーはどのエージェントに入れるかを尋ね、既定ではすべてのプロジェクトに適用します（現在のプロジェクトだけなら `--project` / `-Project`）。再実行するとスキルが更新されます。スキルに必要なのは Python 3.10 以上と Git で、追加パッケージは不要です。コンソールには Node 24 以上が必要です。詳しくは[インストールオプション](docs/install.md)をご覧ください。

## 使い方の例

リポジトリでコーディングエージェントに、自分の言葉で頼んでください。下の行は例です。あなたが決めるべきところでは、Specwright は必ず止まります。

### アイデアを機能にする

```text
start a spec for the refunds flow
```

Specwright は、エージェントがふだん推測で埋めてしまう質問を数個ずつ尋ね、答えをあなたが合意するブリーフにまとめます。そのうえで作業をマイルストーンと機能に分け、それぞれに受け入れ基準とタスクを付けます。会話を短くしたいときは `make the process light` と言ってください。

### 既存のリポジトリがすでにしていることを変える

<p align="center">
  <img src="docs/diagrams/existing-repository.svg" alt="既存のリポジトリでは：あなたが機能を頼み、Specwright がコードの動きを読み、あなたができている部分を確認し、Specwright がバージョン1と変更を書き、あなたが変更を承認する。" width="720" />
</p>

```text
add partial refunds to the checkout
```

依頼が、コードがすでにしていることを変える、直す、補うものなら、Specwright はまずコードを読み、できている部分をあなたに確認します。それが機能のバージョン1になり、依頼はその上の変更になります。今動いているものが誤って上書きされることはありません。

### 作られるものそのものを承認する

```text
accept FEAT-001
```

あなたの承認は機能の正確な文面に結び付きます。あとで一語でも変われば、Specwright は改めて確認します。計画は承認済みの機能からしか作られません。

### 作業が始まってから変える

<p align="center">
  <img src="docs/diagrams/change-request.svg" alt="作ったものへの変更：あなたが変更を頼み、Specwright が変更リクエストを開き、あなたが承認し、コーディングエージェントがそのタスクを実装し、そのあと Specwright が機能の文面を更新する。" width="820" />
</p>

```text
change FEAT-001: allow refunds up to 30 days
```

誰も着手していなければ、機能をその場で編集し、もう一度承認します。作業が始まっていれば、変更は独自のタスクと計画を持つ1つの変更リクエストになり、その最後のタスクが終わった時点で機能に新しい文面が入ります。同じ言葉を含むすべての機能を1つの変更で扱います。

### 作業をコーディングエージェントに渡す

```text
plan FEAT-001
```

sw-forge は承認済みの機能をコーディングセッションに分け、それぞれ `plans/prompts/SESSION-1.md` にプロンプトを用意します。エージェントには1セッションずつ渡してください。複数の人が別々のタスクを同時に計画でき、設定の `session` でセッションの大きさを決めます。

### 作業が終わったか確認する

```text
verify FEAT-001
```

実装されたコードを機能の基準と Definition of Done で確認し、根拠を記録し、機能を動かして見せることを提案します。

### 止めたところから続け、理由を聞く

```text
continue
explain FEAT-001
what if we allow 30 days?
```

`continue` は保存された状態を読み、作業が止まったところから続けます。`explain` は機能、ルール、タスク、決定について、何を、なぜ、もしもに答えます：現在の状況、足りないもの、変更が及ぶ範囲。何も変更しません。

### 欲しいときに図を描く

```text
draw FEAT-001
draw the refund flow as a swimlane in Rail
```

sw-craft は機能、グループ、またはあなたが説明したものの図を1枚、プロジェクトのスタイルか、あなたが指定した10種類のスタイルのどれかで描き、チェックします。下書きの機能には図が埋め込まれ、承認済みの機能では文面の横に置かれます。`audience: agents` では、保存するかどうかと保存先をあなたが選びます。この README の図はすべて、この方法で Rail スタイルで描きました。

### チームと共有する

```text
open the console
publish FEAT-001 to Jira
```

コンソールは `http://127.0.0.1:4173` のローカルページで、チームは作業を見て回り、未解決の質問に答え、機能を承認し、タスクを確認できます。Jira、GitHub、GitLab への公開は、頼んだときだけ、あなたが確認したドライランのあとに行います。

### 手動テストケースを書く

```text
/sw-proof FEAT-001
```

sw-proof は承認済みの機能から、すべての基準、ルールの境界、画面の状態を網羅するテスター向けのテストケースを CSV か JSON で書きます。名前を指定したときだけ動きます。

### エージェントだけで進める

`audience: fusion`（既定）は、あなた、チーム、コーディングエージェントのために書きます。`audience: agents` はすべての質問と承認を残しつつ、人向けの成果物を減らします。コンソールなし、トラッカーへの公開なし、図は頼んだときだけです。

## 7つのスキル

名前を覚える必要はほとんどありません。sw-start があなたの言葉を適切なスキルに渡します。直接呼ぶときは `/sw-start`、`/sw-craft` などを使います。

| スキル | 役割 |
| --- | --- |
| `sw-start` | `.specwright/` を用意し、設定を保存し、作業を再開します（`continue`、`resume REF:FEAT-004`）。 |
| `sw-craft` | 資料を取り込み、アイデアを形にし、機能に分け、基準とタスクを書き、図を描き、レビューを進め、変更を反映します。 |
| `sw-forge` | コーディングセッションを計画し、進捗を記録し、終わった機能を検証します。 |
| `sw-ship` | 頼んだときだけ、確認済みのドライランのあとで Jira、GitHub、GitLab に公開します。 |
| `sw-view` | ローカルコンソール：閲覧、質問への回答、承認、タスクの確認。 |
| `sw-proof` | 承認済みの機能から手動テストケース（CSV または JSON）を作ります。名前を指定したときだけです。 |
| `sw-explain` | どの項目についても、何を、なぜ、もしもを読み取り専用で答えます。 |

## ワークスペース

```text
your-repo/.specwright/
├── INDEX.md                         # ボードと次のステップ
├── inputs/                          # 取り込んだ資料、アセット、スナップショット
├── analysis/                        # 資料マップ、アイデアブリーフ、共有の図
├── design/                          # プロジェクトのデザインセット
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # 仕様、タスク、根拠
│   ├── plans/                       # セッション計画とプロンプト
│   ├── review/                      # レビュー記録
│   └── diagrams/                    # この機能の図
├── records/                         # 未解決の質問、決定、変更
└── .metadata/                       # READ-FIRST.md、生成ファイルと実行時ファイル（無視対象）
```

複数プロジェクトのワークスペースでは、`.specwright/projects/<SCOPE>/` にプロジェクトごとのツリーを持ちます。`API:FEAT-003` のような参照でプロジェクト間をつなぎます。

## 設定

普段の言葉で頼むか（`make the process light`、`lock the stack`、`keep the spec local`）、`workspace.py governance set <key> <value>` を実行します。

- `depth`: `light`（短い会話）または `full`（すべての質問領域）。
- `flow`: 引き継ぎ方式 `auto`、`guided`、`step`。
- `session`: コーディング用プロンプトの大きさ `small`、`medium`、`large`。
- `parallel`: `auto`、`on`、`off`。
- `audience`: `fusion` または `agents`。

正式な署名は常に任意です。仕様のチェックポイント：`checkpoint.py mode --set push|commit|off`（既定は `push`）。

[インストール](docs/install.md) · [セキュリティ](docs/security.md) ·
[規約](docs/conventions.md) · [出典](docs/sources.md) ·
[用語集](docs/glossary.md) · [開発](docs/develop.md) · MIT ライセンス。[LICENSE](LICENSE) と [NOTICE](NOTICE) を参照してください。
