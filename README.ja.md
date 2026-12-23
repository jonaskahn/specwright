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
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="2つの作り方。いつものやり方：アイデア、会議とチャット、チケット、エージェントが推測、レビューで抜けが見つかり、チケットからやり直し。Specwright：アイデア、疑問を解消する会話、あなたが承認する機能、タスク、セッション計画、エージェントが実装し、基準に照らして検証。" width="920" />
</p>

## デモ

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## なぜ使うのか

- **コーディングエージェントは推測で作ります。** 依頼がチャットの一言だと、抜けはコードの中で埋められ、レビューで初めて気づきます。
- **チャットの中の仕様は翌日には消えます。** 次のセッションも次の人も、一からやり直しです。
- **何に合意したのか、誰にもわかりません。** チケットに書かれているのは誰かの要望で、あなたが承認した内容ではありません。

Specwright は先に質問し、その答えを受け入れ基準とタスクを持つ機能に書き、あなたの承認をその正確な文面に結び付けます。エージェントはそれをもとに1セッションずつ実装し、結果は同じ基準で確認されます。

## 使いどころ

| 手元にあるもの | Specwright が用意するもの |
| --- | --- |
| 新しいプロダクトのアイデア | 短い会話、あなたが合意するブリーフ、マイルストーンごとに分けた機能 |
| 既存リポジトリに加える機能 | 今のコードの動きを把握し、そのうえで変更を機能として書く |
| すでに作ったものへの変更 | 同じ機能に対する変更リクエスト（専用のタスク付き） |
| コーディングエージェントに任せる作業 | セッション計画とプロンプト（それぞれ確認項目付き） |
| Jira、GitHub、GitLab を使うチーム | 承認済みの機能とタスクを、頼んだときだけ公開 |

1行の修正なら不要です。エージェントに直接頼んでください。

## どこで動くか

- **あなたのリポジトリの中、** `.specwright/` に置かれます。読めて、差分が取れて、コミットできるただの Markdown です。
- **コーディングエージェントの中：** Claude Code、Codex、Cursor、Gemini CLI、GitHub Copilot など。どれに入れるかはインストーラーが尋ねます。
- **あなたのマシンで：** コンソールはローカルのページで、Jira、GitHub、GitLab への書き込みは公開するときだけです。

## 使い方

### インストール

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

### はじめる

リポジトリ内で、コーディングエージェントにこう頼みます。

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="返金のアイデアから機能の承認までの会話例" width="920" />
</p>

### ふだんの操作

そのまま会話を続けるか、スキル名で呼び出します（`/sw-start`、`/sw-craft` など）。

| こう言うと | こうなります |
| --- | --- |
| `continue` | 作業が止まったところから再開し、あなたの判断が必要なところで再び止まります |
| `accept FEAT-001` | あなたの承認を機能の正確な文面に結び付けます。あとで編集すると改めて確認します |
| `change FEAT-001: allow refunds up to 30 days` | その場で編集するか、作業が始まっていれば変更リクエストを開きます |
| `draw FEAT-001` | プロジェクトのスタイルで機能の図を描きます |
| `explain FEAT-001` | 現在の状況、足りないもの、変更が及ぶ範囲を示します |
| `plan FEAT-001` | エージェント向けのプロンプト付きのコーディングセッション |
| `verify FEAT-001` | 実装したコードを完了の定義に照らして確認します |
| `open the console` | 閲覧、質問への回答、承認ができるローカルページ |
| `publish FEAT-001 to Jira` | まずドライランを行い、あなたが確認した公開を実行します |

計画ができたら、`plans/prompts/SESSION-1.md` をエージェントに渡し、1セッションずつ進めます。コードができたら `verify FEAT-001` を実行します。

### 人向けか、エージェント向けか

`audience: fusion`（既定）は、あなた、チーム、エージェントのために書きます。`audience: agents` はすべての質問と承認を残しつつ、人向けの成果物を減らします。コンソールなし、トラッカーへの公開なし、図は頼んだときだけです。

## 7つのスキル

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="機能のライフサイクル：形づくり、仕様、承認、計画、任意の公開" width="920" />
</p>

| スキル | 役割 |
| --- | --- |
| `sw-start` | `.specwright/` を用意し、設定を保存し、作業を再開します（`continue`、`resume REF:FEAT-004`）。 |
| `sw-craft` | 資料を取り込み、アイデアを形にし、機能に分け、基準とタスクを書き、図を描き、レビューを進めます。 |
| `sw-forge` | 次のコーディングセッションを計画し、進捗を記録し、完了を検証します。 |
| `sw-ship` | 頼んだときだけ、確認済みのドライランのあとで Jira、GitHub、GitLab に公開します。 |
| `sw-view` | `http://127.0.0.1:4173` のローカルコンソール：閲覧、質問への回答、承認、タスクの確認。 |
| `sw-proof` | 承認済みの機能から手動テストケース（CSV または JSON）を作ります。頼んだときだけです。 |
| `sw-explain` | どの項目についても、何を、なぜ、もしもを読み取り専用で答えます：状態、次の一歩、足りないもの。 |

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
