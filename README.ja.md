<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>アイデアを、承認済みの仕様・タスク・実装計画に変えます。</strong><br />
  コーディングエージェント向けのスキルを7つ提供。成果物はファイルとして残り、読んだり、差分を取ったり、コミットしたりできます。
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <strong>日本語</strong> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

## デモ

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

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
# Skills CLI（Node が必要です）
npx skills add jonaskahn/specwright -g
```

スクリプト版のインストーラーは、どのエージェントに入れるかを尋ね、既定ではすべてのプロジェクトに適用します。
現在のプロジェクトだけに入れる場合は `--project` / `-Project` を付けてください。再実行するとアップグレードされます。

**動作環境：** Python 3.10 以上と Git（Python は標準ライブラリのみ使用）。ローカルコンソールには Node 24 以上が必要です。
スクリプト版インストーラー自体は Python も Node も不要です。
バージョン固定や Claude Code プラグインについては[インストールオプション](docs/install.md)をご覧ください。

## 使い方

リポジトリ内で、コーディングエージェントにこう頼みます。

```text
start a spec for the refunds flow
```

Specwright は `.specwright/` を用意し、スコープと作業の好みを尋ねたうえで、
目的、機能の分割、仕様、タスクの順に案内します。
目的・分割・各機能は承認し、タスクは計画の前に確認します。

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="返金のアイデアから機能の承認までの会話例" width="920" />
</p>

続きは普段の言葉で話すか、`/sw-start` や `/sw-craft` などのスキル名を使います。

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

計画ができたら、`plans/prompts/SESSION-1.md` をコーディングエージェントに渡します。
セッションのプロンプトは1つずつ実行します。各プロンプトには確認項目と進捗を記録するコマンドが含まれています。
実装後は `verify FEAT-001` で完了の根拠を確認します。

## 仕組み

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="機能のライフサイクル：整理、仕様化、承認、計画、任意の公開" width="920" />
</p>

- **機能（features）**：成果、受け入れ基準、ルール、制約を定義します。
- **タスク（tasks）**：実装作業を受け入れ基準にひも付けます。
- **計画（plans）**：対象ファイル、変更内容、確認項目、1セッション分のコーディング用プロンプトを示します。
- **グループ（groups）** は関連する機能をまとめ、**マイルストーン（milestones）** は提供順を決め、**タグ（tags）** は作業にラベルを付けます。
- **承認**は内容そのものに結び付きます。内容が変われば再承認が必要になることがあります。
- **完了**には、確認結果の記録と、完了の定義（Definition of Done）に照らした検証が必要です。

機能はそれぞれ独立して進みます。Specwright は仕様と計画を書き、
実装と確認の実行はコーディングエージェントが担当します。トラッカーへの公開は任意で、
明示的な依頼、ドライラン、あらためての確認が必要です。

### `sw-start` — セットアップと再開

ワークスペースを作り、保存された状態を読み取って依頼を振り分けます。技術スタックの設定、
プロジェクトやマイルストーンの整理、名前を指定した機能の再開に使います。`continue` は現在のスコープを進め、
`resume REF:FEAT-004` はその項目を対象にします。

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="保存された状態から特定の機能を再開する" width="920" />
</p>

### `sw-craft` — 作業の定義

元資料の取り込み、既存の挙動の分析、目的の明確化、スコープの機能への分割を行います。
受け入れ基準、ルール、図、タスクを書き、あなたの承認を得ます。
未回答の質問は明示されたままになり、フルレビューでは独立したレビュアーが加わります。

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="仕様を書く前に既存の返金の挙動を分析する" width="920" />
</p>

### `sw-forge` — 計画と検証

承認済みの機能と確認済みのタスクを、ファイル単位の計画と `SESSION-n.md` のプロンプトに変換します。
実装の進捗を記録し、完了の根拠を検証します。
`plan FEAT-001` と頼み、コーディングセッションのあとに `verify FEAT-001` と頼みます。

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="スタックを確認し、セッション用プロンプト付きの実装計画を作る" width="920" />
</p>

### `sw-ship` — トラッカーへの公開

依頼に応じて、承認済みの機能とタスクを Jira、GitHub、GitLab に公開します。
機能、タスク、または両方を選び、変更案を確認してから公開を確定します。

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="公開のドライラン結果を確認して承認する" width="920" />
</p>

### `sw-view` — 閲覧と判断

`open the console` と頼むと、`http://127.0.0.1:4173` でローカルの Web 画面が開きます。
作業、依存関係、トレーサビリティを閲覧でき、質問への回答、機能の承認、タスクの確認もできます。
操作にはエージェントのスクリプトと同じ検証ルールが適用され、エージェントの作業に合わせてデータが更新されます。

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="ワークスペースの最新データでローカルコンソールを起動する" width="920" />
</p>

### `sw-proof` — 手動テストの生成

`/sw-proof FEAT-001` または `/sw-proof refunds` を実行すると、承認済みの機能から手動テストケースを生成します。
出力は CSV または JSON で、基準のカバレッジと不足はコンソールに表示されます。このスキルは依頼したときだけ動きます。

### `sw-explain` — 項目を説明する

`/sw-explain FEAT-001` を実行すると、任意の項目について「何か・なぜか・もし〜なら」に読み取り専用で答えます。状態、次の一歩、役立つもの、足りないものを示します。

## 生成されるワークスペース

仕様はプロジェクトの `.specwright/` ディレクトリに保存されます。

```text
your-repo/.specwright/
├── INDEX.md                         # 作業ボードと次のステップ
├── inputs/
│   ├── sources/                     # 取り込んだ資料
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # 資料マップ
│   └── ideas/                       # アイデアブリーフ
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # 仕様、タスク、完了の根拠
│   ├── FEAT-001.card.md             # 機能の概要
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # レビュー記録
│   └── diagrams/                    # SVG 図
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # 次のエージェントセッション向けの文脈
    ├── generated/                   # 再生成されるグラフ・データ・レポート（無視対象）
    └── run/                         # 実行時の一時ファイル（無視対象）
```

各フォルダーには自動生成の `INDEX.md` ボードがあります。複数プロジェクトのワークスペースでは、
プロジェクトごとに `.specwright/projects/<SCOPE>/` 以下に専用のツリーができます。
`API:FEAT-003` のようなプロジェクト間参照で、ビルド上の依存や共有する契約を追跡します。

## 設定

「プロセスを軽くして」「スタックを固定して」「仕様をローカルに置いて」のように、普段の言葉で頼めます
（`make the process light`、`lock the stack`、`keep the spec local`）。
ガバナンス設定は `workspace.py governance set <key> <value>` でも変更できます。

- `depth`：`light`（各機能を1人の批評者がレビュー）または `full`（ビルダー、テスター、機能ごとに必要な観点とペルソナ）。
- `signoff`：記名での承認を `optional`（任意）または `required`（必須）に設定。
- `flow`：引き継ぎ方式 `auto`、`guided`、`step`。
- `session`：コーディング用プロンプトの大きさ `small`、`medium`、`large`。
- `parallel`：`auto`、`on`、`off`。

仕様のチェックポイントには専用のコマンドがあります：`checkpoint.py mode --set push|commit|off`（既定は `push`）。

## プロジェクト構成

```text
specwright/
├── skills/
│   ├── _shared/                     # 共有の Python ランタイムとリファレンス
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   ├── sw-proof/
│   └── sw-explain/
├── commands/                        # スラッシュコマンドのラッパー
├── console/                         # Svelte 製コンソールのソース
├── templates/                       # ドキュメントテンプレート
├── hooks/                           # エージェントのフック
├── docs/                            # ガイドと SVG イラスト
├── extras/                          # 配布対象外の追加リソース
├── tests/                           # スキルライブラリのテスト
├── workshop/
│   ├── tools/                       # 検証・パッケージング・保守ツール
│   ├── tests/                       # ランタイムと E2E のテスト
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
└── Makefile
```

配布される各スキルには `skills/_shared/` の生成コピーが含まれ、単体でも動作します。

```sh
make lint        # フォーマット、Ruff、リポジトリの検証
make test        # ランタイムとスキルライブラリのテスト
make console     # コンソールの型チェックとテスト（Node 24 のテストは Docker で実行）
```

## その他

[インストール](docs/install.md) · [セキュリティ](docs/security.md) ·
[規約](docs/conventions.md) · [出典](docs/sources.md) ·
[用語集](docs/glossary.md)

MIT ライセンス。[LICENSE](LICENSE) と [NOTICE](NOTICE) をご覧ください。
