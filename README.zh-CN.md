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
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="两种构建方式。常规方式：想法、会议和聊天、工单、智能体猜测、评审发现缺口、返工回到工单。Specwright：想法、把问题谈清楚的对话、你确认的功能、任务、会话计划、智能体实现、按验收标准验证。" width="920" />
</p>

## 演示

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## 为什么

- **编码智能体会按猜测去实现。** 需求只是一条聊天消息时，空白会在代码里被补上，直到评审时你才发现。
- **留在聊天里的规格，第二天就没了。** 下一次会话或下一个人只能从头再来。
- **没人说得清到底确认了什么。** 工单写的是有人想要什么，而不是你确认了什么。

Specwright 先提问，把答案写进带验收标准和任务的功能文件，并把你的确认绑定到确切的文本。智能体据此一次一个会话地实现，结果按同一套验收标准检查。

## 什么时候用

| 你手上有 | Specwright 给你 |
| --- | --- |
| 一个新产品想法 | 一段简短的对话、一份你认可的简报、按里程碑拆分的功能 |
| 要加到现有仓库里的功能 | 先弄清代码现在做什么，再把改动写成功能 |
| 对已上线内容的修改 | 同一功能上的变更请求，带自己的任务 |
| 要交给编码智能体的工作 | 会话计划和提示词，每份都带自己的检查 |
| 使用 Jira、GitHub 或 GitLab 的团队 | 只在你要求时发布已确认的功能和任务 |

一行代码的修复就不必用了，直接让智能体改。

## 在哪里运行

- **在你的仓库里，** 位于 `.specwright/`。纯 Markdown，可阅读、可比对、可提交。
- **在你的编码智能体里：** Claude Code、Codex、Cursor、Gemini CLI、GitHub Copilot 等，安装程序会询问装到哪些。
- **在你的电脑上：** 控制台是本地页面，只有在你发布时，工具才会写入 Jira、GitHub 或 GitLab。

## 怎么用

### 安装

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

### 开始

在你的仓库里，对编码智能体说：

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="从退款想法到确认功能的示例对话" width="920" />
</p>

### 日常使用

接着用平常的话说，或者直接调用技能名（`/sw-start`、`/sw-craft` 等）：

| 你说 | 会发生什么 |
| --- | --- |
| `continue` | 从上次停下的地方继续，遇到需要你决定的事会再停下 |
| `accept FEAT-001` | 把你的确认绑定到功能的确切文本；之后的修改会再次请你确认 |
| `change FEAT-001: allow refunds up to 30 days` | 直接修改，或在已开工后打开一个变更请求 |
| `draw FEAT-001` | 按项目风格画出该功能的图 |
| `explain FEAT-001` | 说明它的状态、缺什么、一次修改会影响到哪里 |
| `plan FEAT-001` | 编码会话，每个都带给智能体的提示词 |
| `verify FEAT-001` | 按完成定义检查实现后的代码 |
| `open the console` | 一个本地页面，用来浏览、回答问题和确认 |
| `publish FEAT-001 to Jira` | 先演练一遍，再执行你确认的发布 |

计划就绪后，把 `plans/prompts/SESSION-1.md` 交给编码智能体，一次一个会话。代码完成后运行 `verify FEAT-001`。

### 给人看，还是给智能体看

`audience: fusion`（默认）为你、你的团队和编码智能体书写。`audience: agents` 保留每个问题和每次确认，但为人写的内容更少：没有控制台、不发布到工单系统，只有你要求时才画图。

## 七个技能

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="功能生命周期：从塑形、规格、确认到规划，以及可选的发布" width="920" />
</p>

| 技能 | 作用 |
| --- | --- |
| `sw-start` | 创建 `.specwright/`，保存设置，恢复工作（`continue`、`resume REF:FEAT-004`）。 |
| `sw-craft` | 导入资料、塑形想法、拆分功能、编写验收标准和任务、画图、组织评审。 |
| `sw-forge` | 规划下一次编码会话，记录进度，验证完成。 |
| `sw-ship` | 只在你要求时发布到 Jira、GitHub 或 GitLab，先演练并由你确认。 |
| `sw-view` | 本地控制台 `http://127.0.0.1:4173`：浏览、回答问题、确认、确认任务。 |
| `sw-proof` | 只在你要求时，从已确认的功能生成手工测试用例（CSV 或 JSON）。 |
| `sw-explain` | 只读地回答任何条目的是什么、为什么、如果怎样：状态、下一步、缺什么。 |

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
