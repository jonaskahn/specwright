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
  <img src="docs/diagrams/how-it-works.svg" alt="Specwright가 일하는 방식, 왼쪽에서 오른쪽으로: 아이디어를 설명하고, 질문을 정리하고, 기능을 승인하고(아직이면 다시 수정), 세션을 계획하고, 한 세션을 만들고, 기준을 확인하고(못 맞추면 다음 세션), 근거와 함께 완료." width="960" />
</p>

## 데모

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## 왜 필요한가

<p align="center">
  <img src="docs/diagrams/two-ways.svg" alt="두 가지 만드는 방식. 흔한 방식: 아이디어는 채팅 메시지 한 줄, 에이전트가 빈틈을 추측하고, 리뷰에서 발견되고, 작업이 한 바퀴 더 돈다. Specwright: 질문을 먼저 정리하고, 정확한 문구를 승인하고, 세션을 계획하고, 에이전트가 한 세션을 만들고, 코드를 기준으로 확인한다." width="820" />
</p>

코딩 에이전트는 추측한 것을 만듭니다. 요청이 채팅 메시지 한 줄이면 빈틈은 코드 안에서 채워지고, 리뷰에서야 드러납니다. Specwright는 먼저 질문하고, 답을 인수 기준과 작업이 있는 기능으로 쓰고, 당신의 승인을 정확한 문구에 묶어 둡니다. 에이전트는 그것을 바탕으로 한 번에 한 세션씩 만들고, 코드는 같은 기준으로 확인됩니다. 모든 것은 저장소의 `.specwright/`에 읽고, 비교하고, 커밋할 수 있는 Markdown으로 남고, Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot 등에서 동작합니다.

한 줄짜리 수정이라면 필요 없습니다. 에이전트에게 바로 요청하세요.

## 설치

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

## 사용 사례

저장소에서 코딩 에이전트에게 자기 말로 요청하세요. 아래 줄은 예시입니다. 당신이 결정할 일이 생기면 Specwright는 언제든 멈춥니다.

### 아이디어를 기능으로 만들기

```text
start a spec for the refunds flow
```

Specwright는 에이전트가 원래라면 추측했을 질문을 몇 개씩 묻고, 답을 당신이 동의하는 브리프로 씁니다. 그런 다음 작업을 마일스톤과 기능으로 나누고, 기능마다 인수 기준과 작업을 붙입니다. 대화를 짧게 하려면 `make the process light`라고 말하세요.

### 기존 저장소가 이미 하는 일을 바꾸기

<p align="center">
  <img src="docs/diagrams/existing-repository.svg" alt="기존 저장소에서: 당신이 기능을 요청하고, Specwright가 코드가 하는 일을 읽고, 당신이 완료된 부분을 확인하고, Specwright가 버전 1과 변경을 쓰고, 당신이 변경을 승인한다." width="720" />
</p>

```text
add partial refunds to the checkout
```

요청이 코드가 이미 하는 일을 바꾸거나, 고치거나, 마저 채우는 것이라면 Specwright는 먼저 코드를 읽고 완료된 부분을 확인해 달라고 합니다. 그것이 기능의 버전 1이 되고, 요청은 그 위의 변경이 됩니다. 그래서 지금 동작하는 것이 실수로 덮어써지지 않습니다.

### 만들어질 것을 정확히 승인하기

```text
accept FEAT-001
```

승인은 기능의 정확한 문구에 묶입니다. 나중에 한 단어라도 바뀌면 Specwright가 다시 묻습니다. 계획은 승인된 기능으로만 씁니다.

### 작업이 시작된 뒤에 바꾸기

<p align="center">
  <img src="docs/diagrams/change-request.svg" alt="이미 만든 작업의 변경: 당신이 변경을 요청하고, Specwright가 변경 요청을 열고, 당신이 승인하고, 코딩 에이전트가 그 작업을 만들고, 그다음 Specwright가 기능 문구를 고친다." width="820" />
</p>

```text
change FEAT-001: allow refunds up to 30 days
```

아무도 시작하지 않았다면 기능을 그 자리에서 고치고 다시 승인합니다. 작업이 시작됐다면 변경은 자체 작업과 계획을 가진 변경 요청 하나가 되고, 그 마지막 작업이 끝날 때 기능에 새 문구가 들어갑니다. 변경 하나가 같은 말을 쓰는 모든 기능을 다룹니다.

### 작업을 코딩 에이전트에게 넘기기

```text
plan FEAT-001
```

sw-forge는 승인된 기능을 코딩 세션으로 나누고, 세션마다 `plans/prompts/SESSION-1.md`에 프롬프트를 둡니다. 에이전트에게 한 번에 한 세션씩 넘기세요. 여러 사람이 서로 다른 작업을 동시에 계획할 수 있고, 설정의 `session`이 세션 크기를 정합니다.

### 작업이 끝났는지 확인하기

```text
verify FEAT-001
```

만든 코드를 기능의 기준과 Definition of Done으로 확인하고, 근거를 기록하고, 기능을 실행해서 보여 주겠다고 제안합니다.

### 멈춘 곳에서 이어 가고, 이유를 묻기

```text
continue
explain FEAT-001
what if we allow 30 days?
```

`continue`는 저장된 상태를 읽고 작업이 멈춘 곳에서 이어 갑니다. `explain`은 어떤 기능, 규칙, 작업, 결정이든 무엇, 왜, 만약에 답합니다: 현재 상태, 빠진 것, 변경이 미치는 범위. 아무것도 바꾸지 않습니다.

### 원할 때 그림 그리기

```text
draw FEAT-001
draw the refund flow as a swimlane in Rail
```

sw-craft는 기능, 그룹, 또는 당신이 설명한 무엇이든 그림 한 장으로 그립니다. 프로젝트 스타일이나 당신이 고른 열 가지 스타일 중 하나로 그리고 검사합니다. 초안 기능에는 그림이 들어가고, 승인된 기능은 문구 옆에 둡니다. `audience: agents`에서는 저장할지, 어디에 둘지 당신이 정합니다. 이 README의 그림은 모두 이렇게 Rail 스타일로 그렸습니다.

### 팀과 공유하기

```text
open the console
publish FEAT-001 to Jira
```

콘솔은 `http://127.0.0.1:4173`의 로컬 페이지로, 팀이 작업을 둘러보고, 열린 질문에 답하고, 기능을 승인하고, 작업을 확인합니다. Jira, GitHub, GitLab 게시는 당신이 요청할 때만, 확인한 드라이 런 뒤에 이루어집니다.

### 수동 테스트 케이스 쓰기

```text
/sw-proof FEAT-001
```

sw-proof는 승인된 기능에서 모든 기준, 규칙 경계, 화면 상태를 다루는 테스터용 테스트 케이스를 CSV나 JSON으로 씁니다. 이름을 불러야만 실행됩니다.

### 에이전트하고만 일하기

`audience: fusion`(기본값)은 당신, 팀, 코딩 에이전트를 위해 씁니다. `audience: agents`는 모든 질문과 승인을 그대로 두고 사람을 위한 문서는 줄입니다. 콘솔 없음, 트래커 게시 없음, 그림은 요청할 때만 그립니다.

## 일곱 가지 스킬

이름을 알 필요는 거의 없습니다. sw-start가 당신의 말을 알맞은 스킬로 보냅니다. 직접 부를 때는 `/sw-start`, `/sw-craft` 등을 씁니다.

| 스킬 | 하는 일 |
| --- | --- |
| `sw-start` | `.specwright/`를 준비하고, 설정을 저장하고, 작업을 이어 갑니다(`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | 자료를 가져오고, 아이디어를 다듬고, 기능으로 나누고, 기준과 작업을 쓰고, 그림을 그리고, 리뷰를 진행하고, 변경을 반영합니다. |
| `sw-forge` | 코딩 세션을 계획하고, 진행을 기록하고, 끝난 기능을 검증합니다. |
| `sw-ship` | 요청할 때만, 확인한 시험 실행 뒤에 Jira, GitHub, GitLab에 게시합니다. |
| `sw-view` | 로컬 콘솔: 둘러보기, 질문 답하기, 승인, 작업 확인. |
| `sw-proof` | 승인된 기능에서 수동 테스트 케이스(CSV 또는 JSON)를 만듭니다. 이름을 불렀을 때만입니다. |
| `sw-explain` | 어떤 항목이든 무엇, 왜, 만약에 대해 읽기 전용으로 답합니다. |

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
