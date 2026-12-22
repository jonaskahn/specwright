<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>아이디어를 승인된 명세, 작업, 구현 계획으로 바꿔 줍니다.</strong><br />
  코딩 에이전트용 스킬 7개. 결과물은 파일로 남아 읽고, 비교하고, 커밋할 수 있습니다.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <strong>한국어</strong>
</p>

## 데모

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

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
# Skills CLI (Node 필요)
npx skills add jonaskahn/specwright -g
```

스크립트 설치 프로그램은 어떤 에이전트에 설치할지 물어보며, 기본값은 모든 프로젝트에 적용하는 것입니다.
현재 프로젝트에만 설치하려면 `--project` / `-Project` 옵션을 사용하세요. 다시 실행하면 업그레이드됩니다.

**실행 환경:** Python 3.10 이상과 Git이 필요하며, Python 표준 라이브러리만 사용합니다. 로컬 콘솔에는 Node 24 이상이 필요합니다.
스크립트 설치 프로그램 자체에는 Python도 Node도 필요하지 않습니다.
특정 버전 고정과 Claude Code 플러그인은 [설치 옵션](docs/install.md)을 참고하세요.

## 사용법

저장소에서 코딩 에이전트에게 이렇게 요청하세요.

```text
start a spec for the refunds flow
```

Specwright가 `.specwright/`를 만들고, 범위와 작업 방식을 물어본 뒤
목적, 기능 분할, 명세, 작업 순으로 안내합니다.
목적, 분할, 각 기능은 직접 승인하고, 작업은 계획 전에 확인합니다.

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="환불 아이디어에서 기능 승인까지의 대화 예시" width="920" />
</p>

이후에는 평소 말투로 이어가거나 `/sw-start`, `/sw-craft` 같은 스킬 이름을 사용하면 됩니다.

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

계획이 준비되면 `plans/prompts/SESSION-1.md`를 코딩 에이전트에게 전달하세요.
세션 프롬프트는 한 번에 하나씩 실행합니다. 각 프롬프트에는 점검 항목과 진행 상황을 기록하는 명령이 들어 있습니다.
구현이 끝나면 `verify FEAT-001`로 완료 근거를 확인합니다.

## 작동 방식

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="기능 수명 주기: 구체화, 명세, 승인, 계획, 선택적 게시" width="920" />
</p>

- **기능(features)**은 결과, 인수 기준, 규칙, 제약 사항을 정의합니다.
- **작업(tasks)**은 구현 작업을 인수 기준과 연결합니다.
- **계획(plans)**은 대상 파일, 변경 내용, 점검 항목, 한 세션 분량의 코딩 프롬프트를 담습니다.
- **그룹(groups)**은 관련 기능을 묶고, **마일스톤(milestones)**은 전달 순서를 정하며, **태그(tags)**는 작업에 라벨을 붙입니다.
- **승인**은 정확한 내용에 묶입니다. 내용이 바뀌면 다시 승인해야 할 수 있습니다.
- **완료**하려면 점검 결과 기록과 완료 정의(Definition of Done)에 따른 검증이 필요합니다.

기능은 각각 독립적으로 진행됩니다. Specwright는 명세와 계획을 작성하고,
구현과 점검 실행은 코딩 에이전트가 맡습니다. 이슈 트래커에 게시하는 것은 선택 사항이며,
명시적인 요청, 사전 실행(dry run), 새로운 확인이 필요합니다.

### `sw-start` — 설정과 재개

작업 공간을 만들고, 저장된 상태를 읽어 요청을 알맞은 곳으로 보냅니다. 기술 스택 설정,
프로젝트와 마일스톤 정리, 이름을 지정한 기능 재개에 사용합니다. `continue`는 현재 범위를 이어서 진행하고,
`resume REF:FEAT-004`는 해당 항목을 지정합니다.

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="저장된 상태에서 이름이 지정된 기능 재개하기" width="920" />
</p>

### `sw-craft` — 작업 정의

원본 자료를 가져오고, 기존 동작을 분석하고, 목적을 명확히 하며, 범위를 기능으로 나눕니다.
인수 기준, 규칙, 다이어그램, 작업을 작성한 뒤 승인을 받습니다.
답하지 않은 질문은 그대로 드러나며, 전체 리뷰에서는 독립 리뷰어가 추가됩니다.

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="변경 사항을 명세하기 전에 기존 환불 동작 분석하기" width="920" />
</p>

### `sw-forge` — 계획과 검증

승인된 기능과 확인된 작업을 파일 단위 계획과 `SESSION-n.md` 프롬프트로 바꿉니다.
구현 진행 상황을 기록하고 완료 근거를 검증합니다.
`plan FEAT-001`을 요청하고, 코딩 세션이 끝난 뒤 `verify FEAT-001`을 요청하세요.

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="스택을 확인하고 세션 프롬프트가 포함된 구현 계획 생성하기" width="920" />
</p>

### `sw-ship` — 트래커에 게시

요청하면 승인된 기능과 작업을 Jira, GitHub, GitLab에 게시합니다.
기능, 작업, 또는 둘 다 선택하고, 제안된 변경 사항을 검토한 뒤 게시를 확정합니다.

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="게시 사전 실행 결과를 검토하고 확정하기" width="920" />
</p>

### `sw-view` — 탐색과 결정

`open the console`을 요청하면 `http://127.0.0.1:4173`에서 로컬 웹 화면이 열립니다.
작업, 의존 관계, 추적성을 살펴보고, 질문에 답하고, 기능을 승인하고, 작업을 확인할 수 있습니다.
모든 동작에는 에이전트 스크립트와 같은 검증 규칙이 적용되며, 에이전트가 작업하는 동안 데이터도 갱신됩니다.

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="작업 공간의 최신 데이터로 로컬 콘솔 시작하기" width="920" />
</p>

### `sw-proof` — 수동 테스트 생성

`/sw-proof FEAT-001` 또는 `/sw-proof refunds`를 실행하면 승인된 기능에서 수동 테스트 케이스를 만듭니다.
결과는 CSV 또는 JSON이며, 인수 기준 커버리지와 빠진 부분은 콘솔에서 확인할 수 있습니다. 이 스킬은 요청할 때만 실행됩니다.

### `sw-explain` — 항목 설명

`/sw-explain FEAT-001`을 실행하면 어떤 항목이든 무엇을, 왜, 만약 ~라면에 읽기 전용으로 답합니다. 상태, 다음 단계, 도움이 되는 것, 빠진 것을 알려 줍니다.

## 생성되는 작업 공간

명세는 프로젝트의 `.specwright/` 디렉터리에 저장됩니다.

```text
your-repo/.specwright/
├── INDEX.md                         # 작업 보드와 다음 단계
├── inputs/
│   ├── sources/                     # 가져온 자료
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # 자료 지도
│   └── ideas/                       # 아이디어 브리프
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # 명세, 작업, 완료 근거
│   ├── FEAT-001.card.md             # 기능 요약
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # 리뷰 기록
│   └── diagrams/                    # SVG 다이어그램
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # 다음 에이전트 세션을 위한 컨텍스트
    ├── generated/                   # 다시 생성되는 그래프, 데이터, 보고서 (무시됨)
    └── run/                         # 임시 실행 파일 (무시됨)
```

각 폴더에는 자동 생성되는 `INDEX.md` 보드가 있습니다. 여러 프로젝트를 쓰는 작업 공간에서는
프로젝트마다 `.specwright/projects/<SCOPE>/` 아래에 별도의 트리가 생깁니다.
`API:FEAT-003` 같은 프로젝트 간 참조로 빌드 의존성이나 공유 계약을 추적합니다.

## 설정

"프로세스를 가볍게", "스택 고정", "명세는 로컬에만 보관"처럼 평소 말투로 요청하세요
(`make the process light`, `lock the stack`, `keep the spec local`).
거버넌스 설정은 `workspace.py governance set <key> <value>`로도 바꿀 수 있습니다.

- `depth`: `light`(기능마다 비평가 한 명이 리뷰) 또는 `full`(빌더, 테스터, 기능별로 필요한 관점과 페르소나).
- `signoff`: 실명 승인 여부 `optional` 또는 `required`.
- `flow`: 인계 방식 `auto`, `guided`, `step`.
- `session`: 코딩 프롬프트 크기 `small`, `medium`, `large`.
- `parallel`: `auto`, `on`, `off`.

명세 체크포인트에는 별도 명령이 있습니다: `checkpoint.py mode --set push|commit|off` (기본값 `push`).

## 프로젝트 구조

```text
specwright/
├── skills/
│   ├── _shared/                     # 공유 Python 런타임과 참고 자료
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   ├── sw-proof/
│   └── sw-explain/
├── commands/                        # 슬래시 명령 래퍼
├── console/                         # Svelte 콘솔 소스
├── templates/                       # 문서 템플릿
├── hooks/                           # 에이전트 훅
├── docs/                            # 가이드와 SVG 일러스트
├── extras/                          # 배포되지 않는 추가 리소스
├── tests/                           # 스킬 라이브러리 테스트
├── workshop/
│   ├── tools/                       # 검증, 패키징, 유지 관리 도구
│   ├── tests/                       # 런타임 및 엔드투엔드 테스트
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
└── Makefile
```

배포되는 각 스킬에는 `skills/_shared/`의 생성된 사본이 포함되어 있어 단독으로도 실행됩니다.

```sh
make lint        # 포맷, Ruff, 저장소 검증
make test        # 런타임 및 스킬 라이브러리 테스트
make console     # 콘솔 타입 검사와 테스트 (Node 24 테스트는 Docker에서 실행)
```

## 더 보기

[설치](docs/install.md) · [보안](docs/security.md) ·
[규칙](docs/conventions.md) · [출처](docs/sources.md) ·
[용어집](docs/glossary.md)

MIT 라이선스. [LICENSE](LICENSE)와 [NOTICE](NOTICE)를 참고하세요.
