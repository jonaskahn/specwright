<p align="center">
  <img src="logo.svg" alt="Specwright 로고" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>먼저 당신과 합의한 뒤, 코딩 에이전트가 그대로 만들 수 있는 명세.</strong><br />
  코딩 에이전트용 스킬 7개. 모든 것이 저장소 안의 Markdown 파일입니다.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <strong>한국어</strong>
</p>

<p align="center">
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="두 가지 만드는 방식. 늘 하던 방식: 아이디어, 회의와 채팅, 티켓, 에이전트의 추측, 리뷰에서 빈틈 발견, 티켓부터 다시 작업. Specwright: 아이디어, 질문을 정리하는 대화, 당신이 승인하는 기능, 작업, 세션 계획, 에이전트가 구현하고 기준에 맞춰 검증." width="920" />
</p>

## 데모

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## 왜 필요한가

- **코딩 에이전트는 추측한 대로 만듭니다.** 요청이 채팅 메시지 하나라면 빈틈은 코드 속에서 채워지고, 리뷰에서야 드러납니다.
- **채팅 속 명세는 내일이면 사라집니다.** 다음 세션도, 다음 사람도 처음부터 다시 시작합니다.
- **무엇에 합의했는지 아무도 모릅니다.** 티켓에는 누군가 원한 것이 적혀 있을 뿐, 당신이 승인한 내용은 없습니다.

Specwright는 먼저 질문하고, 답을 인수 기준과 작업이 있는 기능으로 쓰고, 당신의 승인을 정확한 문구에 묶어 둡니다. 에이전트는 그것을 바탕으로 한 번에 한 세션씩 만들고, 결과는 같은 기준으로 확인됩니다.

## 언제 쓰나

| 가지고 있는 것 | Specwright가 주는 것 |
| --- | --- |
| 새 제품 아이디어 | 짧은 대화, 합의한 브리프, 마일스톤별로 나눈 기능 |
| 기존 저장소에 더할 기능 | 지금 코드가 하는 일을 파악한 뒤, 변경을 기능으로 작성 |
| 이미 만든 것에 대한 변경 | 같은 기능에 대한 변경 요청과 그 전용 작업 |
| 코딩 에이전트에게 넘길 작업 | 세션 계획과 프롬프트, 각각 자체 확인 항목 포함 |
| Jira, GitHub, GitLab을 쓰는 팀 | 요청할 때만 게시되는 승인된 기능과 작업 |

한 줄짜리 수정이라면 필요 없습니다. 에이전트에게 바로 요청하세요.

## 어디서 동작하나

- **당신의 저장소 안,** `.specwright/`에 있습니다. 읽고, 비교하고, 커밋할 수 있는 평범한 Markdown입니다.
- **코딩 에이전트 안에서:** Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot 등. 어디에 설치할지는 설치 프로그램이 묻습니다.
- **당신의 컴퓨터에서:** 콘솔은 로컬 페이지이고, Jira, GitHub, GitLab에는 게시할 때만 씁니다.

## 사용법

### 설치

```sh
# macOS 및 Linux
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

설치 프로그램은 어떤 에이전트를 설정할지 묻고, 기본적으로 모든 프로젝트에 적용합니다(현재 프로젝트만이라면 `--project` / `-Project`). 다시 실행하면 스킬이 업데이트됩니다. 스킬에는 Python 3.10+와 Git만 있으면 되고 패키지는 필요 없습니다. 콘솔에는 Node 24+가 필요합니다. 자세한 내용은 [설치 옵션](docs/install.md)을 보세요.

### 시작하기

저장소 안에서 코딩 에이전트에게 이렇게 요청하세요.

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="환불 아이디어에서 승인된 기능까지의 대화 예시" width="920" />
</p>

### 매일 쓰는 말

계속 대화하거나 스킬 이름으로 부르세요(`/sw-start`, `/sw-craft` 등).

| 이렇게 말하면 | 일어나는 일 |
| --- | --- |
| `continue` | 작업이 멈춘 곳에서 이어 가고, 당신의 결정이 필요한 곳에서 다시 멈춥니다 |
| `accept FEAT-001` | 승인을 기능의 정확한 문구에 묶습니다. 나중에 고치면 다시 묻습니다 |
| `change FEAT-001: allow refunds up to 30 days` | 그 자리에서 고치거나, 작업이 시작됐다면 변경 요청을 엽니다 |
| `draw FEAT-001` | 프로젝트 스타일로 기능의 다이어그램을 그립니다 |
| `explain FEAT-001` | 현재 상태, 빠진 것, 변경이 미치는 범위를 알려 줍니다 |
| `plan FEAT-001` | 코딩 세션과 각 세션의 에이전트용 프롬프트 |
| `verify FEAT-001` | 만든 코드를 완료 정의에 비추어 확인합니다 |
| `open the console` | 둘러보고, 질문에 답하고, 승인하는 로컬 페이지 |
| `publish FEAT-001 to Jira` | 먼저 시험 실행을 하고, 확인한 게시만 실행합니다 |

계획이 준비되면 `plans/prompts/SESSION-1.md`를 에이전트에게 넘기고 한 번에 한 세션씩 진행하세요. 코드가 끝나면 `verify FEAT-001`을 실행하세요.

### 사람을 위해, 또는 에이전트를 위해

`audience: fusion`(기본값)은 당신, 팀, 에이전트를 위해 씁니다. `audience: agents`는 모든 질문과 승인을 그대로 두고 사람을 위한 문서는 줄입니다. 콘솔 없음, 트래커 게시 없음, 다이어그램은 요청할 때만 그립니다.

## 일곱 가지 스킬

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="기능의 수명 주기: 구상, 명세, 승인, 계획, 선택적 게시" width="920" />
</p>

| 스킬 | 하는 일 |
| --- | --- |
| `sw-start` | `.specwright/`를 준비하고, 설정을 저장하고, 작업을 이어 갑니다(`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | 자료를 가져오고, 아이디어를 다듬고, 기능으로 나누고, 기준과 작업을 쓰고, 다이어그램을 그리고, 리뷰를 진행합니다. |
| `sw-forge` | 다음 코딩 세션을 계획하고, 진행을 기록하고, 완료를 검증합니다. |
| `sw-ship` | 요청할 때만, 확인한 시험 실행 뒤에 Jira, GitHub, GitLab에 게시합니다. |
| `sw-view` | `http://127.0.0.1:4173`의 로컬 콘솔: 둘러보기, 질문 답하기, 승인, 작업 확인. |
| `sw-proof` | 승인된 기능에서 수동 테스트 케이스(CSV 또는 JSON)를 만듭니다. 요청할 때만입니다. |
| `sw-explain` | 어떤 항목이든 무엇, 왜, 만약에 대해 읽기 전용으로 답합니다: 상태, 다음 단계, 빠진 것. |

## 작업 공간

```text
your-repo/.specwright/
├── INDEX.md                         # 보드와 다음 단계
├── inputs/                          # 가져온 자료, 에셋, 스냅샷
├── analysis/                        # 자료 지도, 아이디어 브리프, 공용 다이어그램
├── design/                          # 프로젝트 디자인 세트
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # 명세, 작업, 근거
│   ├── plans/                       # 세션 계획과 프롬프트
│   ├── review/                      # 리뷰 기록
│   └── diagrams/                    # 이 기능의 다이어그램
├── records/                         # 열린 질문, 결정, 변경
└── .metadata/                       # READ-FIRST.md, 생성 파일과 실행 파일(무시됨)
```

여러 프로젝트로 된 작업 공간은 `.specwright/projects/<SCOPE>/` 아래에 프로젝트마다 트리를 둡니다. `API:FEAT-003` 같은 참조로 서로 연결합니다.

## 설정

평소 말로 하거나(`make the process light`, `lock the stack`, `keep the spec local`) `workspace.py governance set <key> <value>`를 실행하세요.

- `depth`: `light`(더 짧은 대화) 또는 `full`(모든 질문 영역).
- `flow`: `auto`, `guided`, `step` 인계 방식.
- `session`: `small`, `medium`, `large` 코딩 프롬프트.
- `parallel`: `auto`, `on`, `off`.
- `audience`: `fusion` 또는 `agents`.

공식 서명은 언제나 선택입니다. 명세 체크포인트: `checkpoint.py mode --set push|commit|off`(기본값 `push`).

[설치](docs/install.md) · [보안](docs/security.md) ·
[규칙](docs/conventions.md) · [출처](docs/sources.md) ·
[용어집](docs/glossary.md) · [개발](docs/develop.md) · MIT 라이선스, [LICENSE](LICENSE)와 [NOTICE](NOTICE)를 보세요.
