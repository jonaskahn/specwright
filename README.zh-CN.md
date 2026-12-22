<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>把想法变成经过确认的规格、任务和实施计划。</strong><br />
  七个编码智能体技能，成果以文件形式保存，可阅读、可比对、可提交。
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

## 演示

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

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

安装脚本会询问要为哪些智能体安装，默认应用于所有项目。
若只想用于当前项目，请加上 `--project` / `-Project`。重新运行即可升级。

**运行环境：** Python 3.10+ 和 Git，仅使用 Python 标准库。本地控制台需要 Node 24+。
安装脚本本身既不需要 Python，也不需要 Node。
固定版本和 Claude Code 插件的安装方式见[安装选项](docs/install.md)。

## 使用方法

在你的仓库里，直接对编码智能体说：

```text
start a spec for the refunds flow
```

Specwright 会创建 `.specwright/`，询问范围和工作偏好，然后引导你依次完成目标、功能拆分、规格和任务。
目标、拆分和各项功能由你批准，任务在进入计划前由你确认。

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="从退款需求到功能获批的对话示例" width="920" />
</p>

之后可以继续用自然语言交流，也可以使用 `/sw-start`、`/sw-craft` 等技能名称：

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

计划就绪后，把 `plans/prompts/SESSION-1.md` 交给编码智能体。
每次只运行一个会话提示词，其中包含检查项和记录进度的命令。
实现完成后，用 `verify FEAT-001` 核对完成证据。

## 工作原理

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="功能生命周期：梳理、规格、批准、计划，以及可选的发布" width="920" />
</p>

- **功能（Features）**：定义成果、验收标准、规则和约束。
- **任务（Tasks）**：把实现工作与验收标准一一对应。
- **计划（Plans）**：列出涉及的文件、改动、检查项，以及按会话切分的编码提示词。
- **分组（Groups）** 归类相关功能；**里程碑（milestones）** 决定交付顺序；**标签（tags）** 用于标记工作项。
- **批准** 与具体内容绑定，内容变更后可能需要重新批准。
- **完成** 需要有检查结果的记录，并对照完成定义（Definition of Done）进行验证。

各功能相互独立推进。Specwright 负责撰写规格和计划，编码智能体负责实现并运行检查。
发布到问题跟踪系统是可选的，需要你明确提出，先试运行，再重新确认。

### `sw-start` — 初始化与恢复

创建工作区，读取已保存的状态并分发请求。可用它设置技术栈、组织项目和里程碑，或恢复指定的功能。
`continue` 推进当前范围；`resume REF:FEAT-004` 则针对该条目。

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="根据已保存的状态恢复指定功能" width="920" />
</p>

### `sw-craft` — 定义工作

导入原始资料，分析现有行为，厘清目标，并把范围拆分为功能。
编写验收标准、规则、图表和任务，然后征求你的批准。
未解答的问题会被明确保留；完整评审会加入独立评审者。

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="在编写规格前先分析现有的退款行为" width="920" />
</p>

### `sw-forge` — 规划与验证

把已批准的功能和已确认的任务转化为文件级计划和 `SESSION-n.md` 提示词，记录实现进度并验证完成证据。
先说 `plan FEAT-001`，编码会话结束后再说 `verify FEAT-001`。

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="确认技术栈，生成带会话提示词的实施计划" width="920" />
</p>

### `sw-ship` — 发布到问题跟踪系统

按需把已批准的功能和任务发布到 Jira、GitHub 或 GitLab。
可选择只发布功能、只发布任务或两者都发布，审阅拟议的改动后再确认发布。

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="审阅并确认发布的试运行结果" width="920" />
</p>

### `sw-view` — 浏览与决策

输入 `open the console`，即可在 `http://127.0.0.1:4173` 打开本地网页界面。
可以浏览工作项、依赖关系和可追溯性，回答问题、批准功能、确认任务。
所有操作与智能体脚本使用同一套校验规则，数据会随智能体的工作实时更新。

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="使用当前工作区数据启动本地控制台" width="920" />
</p>

### `sw-proof` — 生成手动测试

运行 `/sw-proof FEAT-001` 或 `/sw-proof refunds`，即可根据已批准的功能生成手动测试用例。
输出为 CSV 或 JSON，控制台会显示验收标准的覆盖情况和缺口。该技能只在你要求时运行。

### `sw-explain` — 解释任意条目

运行 `/sw-explain FEAT-001`，即可对任意条目获得只读的解答：是什么、为什么、如果……会怎样，包括状态、下一步、有帮助的内容和缺失的部分。

## 生成的工作区

规格保存在项目的 `.specwright/` 目录中：

```text
your-repo/.specwright/
├── INDEX.md                         # 工作看板与下一步
├── inputs/
│   ├── sources/                     # 导入的资料
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # 资料地图
│   └── ideas/                       # 想法简报
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # 规格、任务与完成证据
│   ├── FEAT-001.card.md             # 功能摘要
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # 评审记录
│   └── diagrams/                    # SVG 图表
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # 供下一次智能体会话读取的上下文
    ├── generated/                   # 重新生成的图、数据和报告；已忽略
    └── run/                         # 临时运行文件；已忽略
```

各文件夹中都有自动生成的 `INDEX.md` 看板。多项目工作区中，每个项目在 `.specwright/projects/<SCOPE>/` 下有独立的目录树。
`API:FEAT-003` 这样的跨项目引用，用于追踪构建依赖或共享契约。

## 设置

直接用自然语言说明即可：`make the process light`、`lock the stack` 或 `keep the spec local`。
也可以用 `workspace.py governance set <key> <value>` 修改治理设置：

- `depth`：`light`（每个功能由一位评审者把关）或 `full`（构建者、测试者，以及每个功能所需的各类视角和角色）。
- `signoff`：`optional` 或 `required`，是否要求具名批准。
- `flow`：`auto`、`guided` 或 `step`，即交接方式。
- `session`：`small`、`medium` 或 `large`，即编码提示词的大小。
- `parallel`：`auto`、`on` 或 `off`。

规格检查点有单独的命令：`checkpoint.py mode --set push|commit|off`（默认 `push`）。

## 项目结构

```text
specwright/
├── skills/
│   ├── _shared/                     # 共享的 Python 运行时和参考资料
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   ├── sw-proof/
│   └── sw-explain/
├── commands/                        # 斜杠命令封装
├── console/                         # Svelte 控制台源码
├── templates/                       # 文档模板
├── hooks/                           # 智能体钩子
├── docs/                            # 指南和 SVG 插图
├── extras/                          # 额外的、不随发行版提供的资源
├── tests/                           # 技能库测试
├── workshop/
│   ├── tools/                       # 校验、打包与维护工具
│   ├── tests/                       # 运行时与端到端测试
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
└── Makefile
```

每个发行的技能都内置一份自动生成的 `skills/_shared/` 副本，因此可以独立运行。

```sh
make lint        # 格式、Ruff 和仓库校验
make test        # 运行时与技能库测试
make console     # 控制台类型检查与测试（Node 24 测试在 Docker 中运行）
```

## 更多

[安装](docs/install.md) · [安全](docs/security.md) ·
[约定](docs/conventions.md) · [资料来源](docs/sources.md) ·
[术语表](docs/glossary.md)

MIT 许可。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
