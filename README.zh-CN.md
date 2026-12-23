<p align="center">
  <img src="logo.svg" alt="Specwright 标志" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>先和你确认，再交给编码智能体去实现的规格。</strong><br />
  七个编码智能体技能。所有内容都是仓库里的 Markdown 文件。
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <img src="docs/diagrams/how-it-works.svg" alt="Specwright 的工作方式，从左到右：描述想法，把问题谈清楚，确认功能（还不行就退回修改），规划会话，实现一个会话，检查验收标准（未达标就进入下一个会话），完成并留下证据。" width="960" />
</p>

## 演示

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## 为什么

<p align="center">
  <img src="docs/diagrams/two-ways.svg" alt="两种构建方式。常规方式：想法写在一条聊天消息里，智能体猜测空白，评审发现问题，工作再绕一圈。用 Specwright：先把问题谈清楚，你确认确切的文本，规划会话，智能体实现一个会话，代码按验收标准检查。" width="820" />
</p>

编码智能体会按它猜的去实现。需求只是一条聊天消息时，空白就在代码里被填上，你要到评审时才发现。Specwright 先提问，把答案写进带验收标准和任务的功能文件，并把你的确认绑定到确切的文本。智能体据此一次一个会话地实现，代码按同一套验收标准检查。一切都留在你仓库的 `.specwright/` 里，是可以阅读、比较和提交的 Markdown，并可在 Claude Code、Codex、Cursor、Gemini CLI、GitHub Copilot 等环境中使用。

一行代码的修复就不必用了，直接让智能体改。

## 安装

```sh
# macOS 和 Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# Skills CLI（需要 Node）
npx skills add jonaskahn/specwright -g
```

安装程序会询问要设置哪些智能体，默认对所有项目生效（只装到当前项目用 `--project` / `-Project`）。再次运行即可更新技能。技能需要 Python 3.10+ 和 Git，不需要额外的包；控制台需要 Node 24+。更多内容见[安装选项](docs/install.md)。

## 使用场景

在你的仓库里，用你自己的话对编码智能体说。下面几行只是示例；凡是该由你决定的地方，Specwright 都会停下来。

### 把想法变成功能

```text
start a spec for the refunds flow
```

Specwright 提出那些智能体本来会靠猜的问题，每次几个，并把答案写进一份由你认可的简报。然后把工作拆成里程碑和功能，每个功能都有验收标准和任务。想要更短的对话，就说 `make the process light`。

### 修改现有仓库已有的行为

<p align="center">
  <img src="docs/diagrams/existing-repository.svg" alt="在现有仓库中：你提出功能，Specwright 读取代码现在做什么，你确认哪些已完成，Specwright 写出版本 1，再写出改动，你确认改动。" width="720" />
</p>

```text
add partial refunds to the checkout
```

当需求要修改、修复或补全代码已有的行为时，Specwright 会先读代码，并请你确认哪些已经完成。这成为该功能的版本 1，你的需求则作为在它之上的改动，这样今天能用的东西不会被意外覆盖。

### 确认的就是要实现的

```text
accept FEAT-001
```

你的确认绑定到功能的确切文本。之后改动一个词，Specwright 都会再次请你确认。计划只会根据已确认的功能编写。

### 开工之后再修改

<p align="center">
  <img src="docs/diagrams/change-request.svg" alt="对已实现工作的修改：你提出修改，Specwright 打开一个变更请求，你确认它，编码智能体完成它的任务，然后 Specwright 更新功能文本。" width="820" />
</p>

```text
change FEAT-001: allow refunds up to 30 days
```

在任何人开工之前，功能会直接修改，你再确认一次。开工之后，修改会成为一个变更请求，有自己的任务和计划，等其中最后一个任务完成时，功能才换成新的文本。一次修改会覆盖所有写着相同字句的功能。

### 把工作交给编码智能体

```text
plan FEAT-001
```

sw-forge 把已确认的功能切成多个编码会话，每个会话在 `plans/prompts/SESSION-1.md` 里有一个提示词。一次交给智能体一个会话。多人可以同时规划不同的任务，设置里的 `session` 决定一个会话的大小。

### 检查工作是否完成

```text
verify FEAT-001
```

按功能的验收标准和完成定义（Definition of Done）检查已实现的代码，记录证据，并提出可以把功能运行起来给你看。

### 从上次停下的地方继续，并问为什么

```text
continue
explain FEAT-001
what if we allow 30 days?
```

`continue` 读取保存的状态，从工作停下的地方继续。`explain` 回答任何功能、规则、任务或决定的是什么、为什么、如果怎样：它的状态、缺什么、一次修改会影响到哪里。它从不修改任何东西。

### 需要时画一张图

```text
draw FEAT-001
draw the refund flow as a swimlane in Rail
```

sw-craft 为一个功能、一个分组或你描述的任何内容画一张图，使用项目的风格或你指定的十种风格之一，并检查它。图会放进草稿状态的功能；已确认的功能则把图放在文本旁边。在 `audience: agents` 下，由你决定是否保存以及存在哪里。这个 README 里的每张图都是这样画的，用的是 Rail 风格。

### 和团队共享

```text
open the console
publish FEAT-001 to Jira
```

控制台是 `http://127.0.0.1:4173` 上的本地页面，你的团队可以在上面浏览工作、回答待定问题、确认功能和确认任务。只有在你要求时，才会在你确认试运行结果后发布到 Jira、GitHub 或 GitLab。

### 编写手工测试用例

```text
/sw-proof FEAT-001
```

sw-proof 根据已确认的功能为测试人员编写测试用例，覆盖每条验收标准、每个规则边界和每种界面状态，输出 CSV 或 JSON。只有你点名时它才运行。

### 只和智能体一起工作

`audience: fusion`（默认）为你、你的团队和编码智能体书写。`audience: agents` 保留每个问题和每次确认，但为人写的内容更少：没有控制台、不发布到工单系统，只有你要求时才画图。

## 七个技能

你很少需要记住它们的名字：sw-start 会把你的话交给合适的那个。也可以用 `/sw-start`、`/sw-craft` 等直接调用。

| 技能 | 作用 |
| --- | --- |
| `sw-start` | 创建 `.specwright/`，保存设置，恢复工作（`continue`、`resume REF:FEAT-004`）。 |
| `sw-craft` | 导入资料、塑形想法、拆分功能、编写验收标准和任务、画图、组织评审、应用修改。 |
| `sw-forge` | 规划编码会话，记录进度，验证已完成的功能。 |
| `sw-ship` | 只在你要求时发布到 Jira、GitHub 或 GitLab，先演练并由你确认。 |
| `sw-view` | 本地控制台：浏览、回答问题、确认功能、确认任务。 |
| `sw-proof` | 从已确认的功能生成手工测试用例（CSV 或 JSON），只在点名时运行。 |
| `sw-explain` | 只读地回答任何条目的是什么、为什么、如果怎样。 |

## 工作区

```text
your-repo/.specwright/
├── INDEX.md                         # 看板和下一步
├── inputs/                          # 导入的资料、素材、快照
├── analysis/                        # 资料地图、想法简报、共享图
├── design/                          # 项目设计集
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # 规格、任务和证据
│   ├── plans/                       # 会话计划和提示词
│   ├── review/                      # 评审记录
│   └── diagrams/                    # 该功能的图
├── records/                         # 未决问题、决定、变更
└── .metadata/                       # READ-FIRST.md；生成文件和运行文件（已忽略）
```

多项目工作区在 `.specwright/projects/<SCOPE>/` 下为每个项目保留一棵目录树；`API:FEAT-003` 这样的引用可以跨项目关联。

## 设置

用平常的话说（`make the process light`、`lock the stack`、`keep the spec local`），或运行 `workspace.py governance set <key> <value>`：

- `depth`: `light`（更短的对话）或 `full`（覆盖每个问题领域）。
- `flow`: `auto`、`guided` 或 `step` 交接方式。
- `session`: `small`、`medium` 或 `large` 的编码提示词。
- `parallel`: `auto`、`on` 或 `off`。
- `audience`: `fusion` 或 `agents`。

正式签署始终是可选的。规格检查点：`checkpoint.py mode --set push|commit|off`（默认 `push`）。

[安装](docs/install.md) · [安全](docs/security.md) ·
[约定](docs/conventions.md) · [资料来源](docs/sources.md) ·
[术语表](docs/glossary.md) · [开发](docs/develop.md) · MIT 许可，见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
