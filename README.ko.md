# Aquarium

<img alt="Aquarium AI Fleet 엔지니어링 생태계" src="plugins/aquarium/assets/hero.png" width="100%">

**Vibe coding이 아니라, AI Fleet으로 하는 소프트웨어 엔지니어링.**

[English](README.md) · 한국어

[Root Kernel](https://rootkernel.xyz) 제작 · 지원: [cs@rootkernel.xyz](mailto:cs@rootkernel.xyz)

Claude 설계 · AI Fleet 구현

Aquarium은 **Antigravity(AGY)**, **Claude Code**, **Codex**, **ZCode(GLM)** 네 가지 host에서 AI Fleet으로 신뢰할 수 있는 소프트웨어를 만들기 위한 플러그인입니다. 이 저장소는 단일 원본이며 네 host 모두를 위한 1급 패키징을 함께 배포합니다. Aquarium은 전문화된 에이전트, 모델, 개발 도구를 하나의 워크플로로 연결하되 세 가지 규칙을 지킵니다. 모든 task는 추적되는 상태를 가지고, 완료는 검증된 증거를 요구하며, 영향이 큰 행동은 사용자의 승인을 기다립니다.

Aquarium은 vibe coding을 넘어 Agentic Engineering, Loop Engineering, Graph Engineering, 그리고 그다음의 practice를 향해 나아갑니다. 이들은 별개의 제품이나 고정된 성숙도 모델이 아닙니다. AI 작업이 더 전문화되고, 더 반복적이며, 더 긴밀히 연결되고, 더 책임 있는 형태로 발전하는 방향을 가리킵니다.

## 지원 에이전트 Host

이 저장소(`irootkernel/aquarium`) 하나에서 네 host 패키지를 직접 제공합니다. 패키징, 격리된 hook, 공통 4-host 런타임 어댑터(`plugins/aquarium/references/host-runtime-adapter.md` 및 `plugins/aquarium/references/hosts/{agy,claude,codex,zcode}.md`) 기반 역할 라우팅, 동반 도구 검사를 각 host에 맞게 구성합니다.

- **Antigravity(AGY)**: `.antigravity-plugin/`, 루트 `hooks.json`, `rules/aquarium-agy-runtime.md`(`trigger: model_decision`), `invoke_subagent` 우선 네이티브 위임(`research` 정적 리뷰어, 권한을 제한한 `define_subagent` 셸 검증자·`SO`·`release-qa`, 단독 Writer `self` 및 깨끗한 부모 체크아웃 조건의 선택형 단일 Writer `workspace: "share"` 패치 수확)과 사용자 승인 시 선택적 `swarm`(단일 host `epic-handler`의 `swarm{action:"models"}` 기반 역할별 모델 지정, 동일 모델 `epic-squad`, `release-qa`; `P03`/`P06`에서 조건부 제안)
- **Claude Code**: `.claude-plugin/`, `hosts/claude/hooks.json`, `hosts/claude/adapter.md`, `hosts/claude/agents/*.md`(`model: inherit`), `$CLAUDE_CONFIG_DIR/skills/` 절대 심볼릭 링크
- **Codex**: `.codex-plugin/`, `hosts/codex/hooks.json`, 기본 네이티브 subagent, `[features].hooks` 및 `/hooks` 신뢰 승인
- **ZCode(GLM)**: `.zcode-plugin/`, 루트 마켓플레이스 소스, `hosts/zcode/hooks.json`, 내장 `Agent` 역할 라우팅(외부 Herdr `herdr-zcode` 사실 수집용 `SO`와 분리)

## Aquarium을 만드는 방식

Aquarium 자체도 AI Fleet이 만들고 architect는 Claude가 맡습니다. Claude는 이 단일 저장소에서 설계를 정하고, Fleet이 AGY, Claude Code, Codex, ZCode 전반의 구현과 검증을 수행합니다.

## 왜 Aquarium인가

AI 도구가 아무리 뛰어나도 하나씩 따로 쓰면 맥락, 승인, task 상태, 증거를 엔지니어가 직접 챙겨야 합니다. Aquarium은 이 도구들을 하나의 워크플로로 묶고 다음 규칙을 지킵니다.

- **작업에는 identity가 있습니다.** 수행 대상 task나 epic은 roadmap 안에서 ID와 lifecycle 상태를 가집니다. Commit은 `task-commit`을 거치며, 사용자가 확인한 lifecycle 변경을 건너뛰지 않고 함께 기록합니다. Commit 메시지의 `Aquarium-Workflow`, `Aquarium-Epic`, `Aquarium-Task` attribute는 해당 변경을 책임진 스킬과 epic, task를 기록합니다. Setup 변경을 나중에 commit할 때도 원본 스킬 정보는 유지됩니다.
- **수행은 단계와 gate로 나뉩니다.** Task, Epic Goal, Validation, feature/project/refactor Design과 Diagnosis는 실제 작업에 맞는 Procedure를 선택합니다. 적절한 정의를 재사용하거나 검증을 거친 변형·조합을 준비하며, 해당 작업과 검사, 독립 평가, 선택한 리뷰 의무를 지킵니다. Plan을 승인하기 전에는 아무것도 바꾸지 않습니다. 해당하는 모든 roadmap 요구사항은 현재 증거와 대응되어야 합니다. Closeout은 사용자의 명시적 승인을 기다립니다. 채택한 정의는 복구를 위해 로컬에 보존합니다. 성공적으로 사용한 뒤에는 재사용할 가치가 있는 Procedure 전체나 일부를 라이브러리에 보존하도록 제안할 수 있습니다. 정확한 내용에는 사용자의 동의가 필요하고, 원래 워크플로를 마무리한 뒤 적용하며 commit에는 별도 권한이 필요합니다. 거절해도 완료한 작업과 로컬 복구 자료는 유지합니다.
- **증거는 검증됩니다.** 명령의 exit code가 pass/fail을 결정합니다. Review finding은 Aquarium이 로컬에서 타당성과 우선순위를 다시 판단하기 전까지 참고 의견(advisory)입니다. 승인된 handler는 유효한 문제를 수정하고 검증합니다. 직접 검증으로 결과를 확정할 수 있는 단순 수정은 로컬에서 종결하고, 추가 판단이 필요한 변경은 다시 review합니다. Low 문제는 범위에 따라 로컬에서 고치거나 deferred-feedback에 등록하고, 구조적인 작업이면 TODO 후보로 남깁니다. 이렇게 정해진 Low 묶음을 모두 처리하고 검사했다면 과거 건수만을 이유로 review를 반복하지 않습니다.
- **증거에는 보존 위치가 있습니다.** Git에서 제외된 Mulgae, Gaori, Podway runtime artifact와 Sorage의 runtime artifact(파생 `.sorage/**` 마커와 Vault Git 작업 트리 바깥의 Installation 상태 디렉터리에 남는 Exchange 작업 본문)는 현재 workflow를 지원할 뿐 roadmap 이력이나 영속적인 repository authority가 되지 않습니다. Downstream correctness를 위해 장기 보존이 꼭 필요할 때만 검토된 bounded artifact를 canonical documentation 밖의 tracked package로 승격합니다.
- **Loop에는 한계가 있습니다.** Clean review가 나오면 loop는 즉시 끝납니다. Review 예산은 반드시 소진해야 하는 횟수가 아니라 상한입니다. 직접 검증으로 종결할 수 있는 수정은 로컬에서 처리하고, 추가 판단이 필요한 변경은 승인된 확인 review를 받습니다.
- **불변식과 테스트는 계약입니다.** `aquarium-test-contract/v2` 저장소는 자동화하기 어려운 반복 검증 시나리오를 저장소 내부 `tests/manual-e2e/`(`ME2E-NNN`)에 관리해 기존 `GATE-*` Design Gate를 대체합니다(레거시 `v1` 저장소만 유지). 공통 테스트 계약은 prepare, unit, integration, E2E를 순서대로 실행하고 `make release`를 선언한 저장소에서는 `release-preflight`와 패키징만 수행하도록 경량화하며, 전제 조건이 빠지면 건너뛰지 않고 실패하고 새 프로젝트에는 waiver를 주지 않습니다.
- **권한은 사용자에게 있습니다.** 도구 설치, provider로의 source 전송, staging, commit, push, publication은 각각 따로 승인을 받습니다. `new-feature`는 요청한 범위의 설계 문서를 작업 트리에 적용합니다. 실제 파일을 검토하고 수정을 요청할 수 있으며, 최종 내용을 수용한 뒤 전달을 마칩니다. 다른 설계 workflow와 setup 파일은 기존 exact diff 승인을 유지합니다. 로컬 hook은 roadmap 저장소에서 직접 실행한 shell commit을 잡아 `task-commit` 경로로 안내합니다.
- **작업은 멈추고, 재개하고, 인계할 수 있습니다.** `task-handler`와 `epic-handler`는 plan-only 실행, 다른 에이전트로의 명시적 plan handoff, 기존 session 재개를 지원합니다. Plan만으로는 runtime state가 생기지 않습니다.

이 단일 원본은 Antigravity(AGY), Claude Code, Codex, ZCode 각 host에 맞게 동작합니다. Aquarium은 서로 바꿔 쓸 수 있는 도구를 추상화하는 대신 정해진 toolchain을 의도적으로 통합합니다. 네 플러그인 host, Dolgorae, Herdr, Podway, Sanho, Mulgae, Gaori, Sorage, Haepari, Haeryong, `stack-diagram`, Ouroboros, Lora, Deslop, Humanizer, im-not-ai 사이의 계약은 Aquarium이 소유합니다. 각 계약은 도구를 언제 실행하고 무엇을 결정하게 할지, 그 출력을 다음 단계의 증거로 어떻게 쓸지를 정합니다.

## 설치

사용하는 host에 맞춰 `irootkernel/aquarium`에서 Aquarium을 설치합니다. 처음 설치하는 경우 아래 설치 명령과 **설치 후 최초 1회 설정** 순서만 진행하면 되며, 예전에 구형 단일-host 에디션이나 `v0.1.23` 수동 패키지를 설치했던 경우에만 [업그레이드 및 기존 패키지 마이그레이션](#업그레이드-및-기존-패키지-마이그레이션)을 먼저 따릅니다.

- **Antigravity(AGY):** 저장소 체크아웃(또는 릴리스 `aquarium-v0.1.24-agy.zip` 해제 디렉터리)에서 직접 설치하거나, Partner Marketplace 등재 후 해당 마켓플레이스에서 설치합니다(`rules/aquarium-agy-runtime.md`와 루트 `hooks.json`이 함께 활성화됩니다).

  ```bash
  git clone https://github.com/irootkernel/aquarium.git
  agy plugin install ./aquarium/plugins/aquarium
  # Partner Marketplace 등재 후:
  # agy plugin install aquarium@antigravity-plugins-partners
  ```

- **Claude Code:** `irootkernel/aquarium`을 `root-kernel` 마켓플레이스로 추가해 `aquarium@root-kernel`을 설치합니다(`hosts/claude/hooks.json`과 `hosts/claude/agents/*.md`를 사용하며, sparse checkout 시 소스 앞에 `--sparse .claude-plugin plugins`를 붙일 수 있습니다).

  ```bash
  claude plugin marketplace add irootkernel/aquarium
  claude plugin install aquarium@root-kernel
  ```

- **Codex:**

  ```bash
  codex plugin marketplace add irootkernel/aquarium --ref main
  codex plugin add aquarium@root-kernel
  ```

  설치나 업그레이드 후 Codex를 재시작해 `/hooks`에서 Aquarium의 roadmap commit guard(`hosts/codex/hooks.json`)를 신뢰하도록 설정합니다.
- **ZCode(GLM):** `irootkernel/aquarium`을 체크아웃한 뒤 저장소 루트 카탈로그를 등록하고 `aquarium@root-kernel`을 설치합니다.

  ```bash
  git clone https://github.com/irootkernel/aquarium.git
  zcode plugins marketplace add ./aquarium
  zcode plugins install aquarium@root-kernel
  ```

  설치된 마켓플레이스 플러그인은 `workspace-hook-trust-v1.json` 없이 `hosts/zcode/hooks.json`을 직접 실행하며, `zcode hooks trust`는 `.zcode/config.json` 또는 `zcode.json`의 워크스페이스 hook을 관리합니다(`disable-model-invocation: true`는 선언되지만 ZCode `0.18.0`에서는 host 한계상 강제되지 않습니다).

### 설치 후 최초 1회 설정

플러그인 설치 자체는 스킬·규칙·hook만 등록하며 외부 CLI나 작업 저장소를 자동으로 바꾸지 않습니다. 처음 설치한 환경에서 실제 개발 작업을 시작하기 전에 다음 순서로 한 번만 설정합니다.

1. 선택한 host에서 새 세션을 엽니다(Codex는 먼저 `/hooks` 신뢰 승인을 마칩니다).
2. **`$aquarium:dev-setup-global`**(활성 host에 맞춰 `--host agy|claude|codex|zcode` 지정)을 한 번 실행하고 승인해 `aquarium-python`, `~/.agents/skills/` 공용 도구와 21개 표준 신뢰 스킬(선택형 `use-haeryong`, `stack-diagram` 포함), host 필수 컴패니언(AGY는 `agy-fast` + `gemini-frontend-design`/`demolab`, Claude Code는 `$CLAUDE_CONFIG_DIR/skills/` 절대 심볼릭 링크이며 설치하지 않은 선택형 스킬은 `not_installed`로 분류해 준비 상태를 떨어뜨리지 않음), host별 MCP 설정을 맞춥니다.
3. 실제 작업을 진행할 저장소마다 **`$aquarium:setup`**(또는 개발 설정만 필요할 때 `$aquarium:dev-setup`)을 실행해 관리형 Podway v3 프로시저, `AGENTS.md`, 문서·테스트 계약을 적용합니다.

로컬 hook은 네 host 모두에서 roadmap 저장소의 직접 shell commit을 잡아냅니다. 다만 완전한 강제 장치는 아니어서, 다른 도구가 간접적으로 만든 commit은 hook을 거치지 않을 수 있습니다.

Aquarium 플러그인 설치와 업데이트는 각 host의 플러그인 관리 기능으로 처리합니다. 플러그인만 설치하거나 업데이트하는 요청을 처리할 때는 `$aquarium:dev-setup-global`을 호출하거나 전역 도구 진단을 시작하지 않습니다. 전역 개발 도구 설정이 필요하면 별도로 요청합니다.

Aquarium은 third-party skill이나 문서 source를 저장소에 내장(vendor)하지 않습니다. `$aquarium:dev-setup-global`은 정확한 upstream source를 기준으로 `~/.agents/skills/`(통합된 `humanize-korean`, 선택형 `use-haeryong`·`stack-diagram`, `$CLAUDE_CONFIG_DIR/skills/` 절대 심볼릭 링크, `~/.aquarium/backups/` 백업·충돌 점검, `--host agy|claude|codex|zcode` 범위 지정 검사 포함)의 user-global 도구를 진단하고 업데이트합니다. `$aquarium:dev-setup`은 canonical global skill의 존재를 신뢰하고 repository 설정과 `AGENTS.md`를 관리합니다. 프로젝트마다 영문 문서에는 Humanizer를, 한글 문서에는 im-not-ai를 마지막 윤문 단계로 쓸 수 있습니다. Upstream `$deslop` skill은 canonical 워크플로와 직접 phase 실행을 포함해 Task refinement가 필요한 경우에 필수입니다.

외부 패키지가 필요한 Aquarium의 Python 보조 도구는 `$aquarium:dev-setup-global`에서 준비한 사용자 공용 가상환경을 사용합니다. 여러 프로젝트에서 PyYAML과 `jsonschema`를 재사용하며 프로젝트 가상환경이나 글로벌 Python 패키지는 변경하지 않습니다. 기존 사용자는 업데이트 후 이 환경을 한 번 준비해야 합니다. 플러그인 설치만으로는 자동 설치되지 않으며 초기 실행에는 Python 3.11 이상이 필요하며 가상환경 생성에는 런타임 계약에 명시된 Apple Silicon CPython wheel 지원 범위를 따릅니다. 표준 라이브러리만 사용하는 설정 검사는 환경 준비 전에도 실행할 수 있습니다. Podway opt-out과 Git 저장소가 아닌 `new-project` 경로는 기존의 무의존 동작을 유지합니다([Python 런타임 설정](plugins/aquarium/references/python-runtime.md)).

## 공용 개발 채널 종료

Aquarium은 선택 사항이던 `aquarium-dev` manager, launcher, MCP server와 producer target을 제거했습니다. 호스트에서는 설치된 정식 도구와 임시 fixture로 개발하고, 후보 설치가 필요한 검증은 전용 UTM VM에서 수행합니다. 호스트의 VM adapter는 공용 채널 없이도 commit이 고정된 플러그인 artifact를 만듭니다.

기존 설치의 native 설정 전환, 활성 session·client 정리와 정확한 legacy 상태 삭제에는 별도 승인이 필요합니다. 소스 제거만으로 호스트에서 채널이 비활성화되었다고 판단하지 않습니다. 과거 전환 관찰 기록은 [`tests/vm/README.md`](tests/vm/README.md)에 보존되어 있으며, 운영·개발 환경 분리 결정은 [ADR-0008](docs/architecture-decision-records/0008-separate-development-and-production-environments.md)을 참고합니다.

## 주요 워크플로

1. **Shape** — `$aquarium:new-project`는 목표를 승인된 PRD와 첫 roadmap으로 만듭니다. `$aquarium:new-feature`와 `$aquarium:refactor`는 epic 하나를 만들거나 수정합니다. `$aquarium:war-room`은 어려운 버그를 진단해 다음 작업 단위를 제안하거나, 수정이 필요 없음을 확인하거나, 조사가 미완료임을 보고합니다. 수정 코드는 쓰지 않습니다.
2. **Deliver** — `$aquarium:task-handler`는 roadmap task 하나를 위의 단계로 수행합니다. `$aquarium:epic-handler`는 승인된 실행 범위 안에서 [4-host 런타임 어댑터](plugins/aquarium/references/host-runtime-adapter.md)를 통해 AGY·Claude Code·Codex·ZCode 단일 host 네이티브 위임을 수행하며(AGY에서는 `invoke_subagent` 우선 위임이 기본이고 사용자가 승인한 경우에만 `swarm{action:"models"}` 기반 선택적 `swarm` 역할별 모델 지정과 깨끗한 부모 체크아웃 조건의 단일 Writer `workspace: "share"` 패치 수확을 사용하며 단일 host 내부 역할 위임에는 Sorage Channel을 쓰지 않되 사용자가 명시적으로 요청하거나 Commander가 중개하는 소유자 수준 Sorage 협업은 지원하고 명시적 `CLI + model` 프로필은 `$aquarium:epic-squad`로 안내합니다), 각 Task를 구현·검증·리뷰하고 `$aquarium:task-commit`으로 커밋한 뒤 epic 전체를 감사하고 문제를 수정합니다. Task 완료 판정과 내부 검증은 사용자의 위임에 따라 진행하며 최종 종료 변경분까지 준비한 후 전체 결과의 수락을 요청합니다.
3. **Validate** — `$aquarium:epic-validator`는 완료된 epic을 처음부터 다시 검증하고 확인된 gap을 해소합니다. Task·Epic·검증 workflow는 작업 규모를 기준으로 작은 작업에 Mulgae, 중간 작업에 Subagent Review, 큰 작업에 Herdr를 추천하며 난이도와 영향을 함께 고려합니다. 사용자는 review 경로 또는 명시적인 coordinator waiver를 선택합니다. 각 경로는 필요한 조건을 따로 확인하며 자동으로 다른 경로로 전환하지 않습니다. `$aquarium:mulgae-review`는 지정한 변경 또는 완료 대상을 한 번 검토하고 결과를 보고합니다. `$aquarium:herdr-review`는 단일 런타임 `herdr-core`(`hc`, `ADR-0019`)에서 명시적으로 요청한 새 reviewer(`c-rev-<id>` <-> `[C] rev-<id>`)를 실행해 staged, HEAD, commit, range 대상을 검토합니다. 명시적으로 단독 호출하면 `staged`를 기본 대상으로 삼고 결과만 보고하며, `$aquarium:herdr-review-repeat`으로 합의 대화를 이어갈 수 있도록 터미널을 유지합니다. Handler 위임과 직접 `task-review` 체크포인트는 결과 인정과 필요한 Squad Channel 복구를 마치는 즉시 이번에 생성한 터미널을 닫습니다. `$aquarium:subagent-review`는 현재 harness의 새 기본 reviewer 세 명이 같은 대상과 Review Brief를 받아 각자 검토합니다. UI 관련 작업에는 UI/UX 전문가 한 명을 추가합니다. 단독 호출과 workflow의 review 경로 모두 지원합니다. Aquarium은 finding을 확인하고 technical verdict와 completion assessment를 구분합니다.
4. **Release** — `$aquarium:release-handler`는 `v2` 저장소의 5단계 freeze 전 수렴을 두 번의 승인으로 묶어 실행합니다. `Gate 1`에서 버전, 모드, Stage 1 `CHANGELOG.md` 정리안, 자동·`tests/manual-e2e/` 검증 계획, `tests/manual-e2e/**` 단일 커밋에 대한 조건부 QA-neutral 재사용, Stage 4–5 규칙, 선택적 다음 주기 heading, 제한된 로컬 `$aquarium:task-commit` 권한을 승인하면 Stage 1–5를 중단 없이 진행합니다. `Conditional Stop 1-A`는 배포 대상·`CHANGELOG.md` 의미 변경, `[REL]` 이후 Stage 5 실패, 무효·미통과 QA-neutral 주장, 대화형 `haepari-vm`·`light` 모드 SHA 불일치, 원격 충돌에서만 멈춥니다. `Gate 2`는 배포 승인을 한 번에 받되 원격 단계 전후 `v5` 검사를 유지하고 `stop`, `advanced` 원격 드리프트, 완료 평가 실패 시 남은 권한(다음 주기 포함)을 즉시 회수하며 `ADR-0008`에 따라 `~/.local`을 덮어쓰지 않습니다. 수시 BDD 점검은 `$aquarium:release-handler --manual-e2e [ID|domain|all]`(`--qa-only` 별칭)으로 실행합니다. 기존 `$aquarium:release-qa`는 미이행 `v1` 저장소 호환용으로 남겨 두었으며, retarget-only와 별도 요청한 다음 주기 heading 수정은 기존 제한 경로를 따릅니다.

진행 중인 릴리스는 설치된 workflow로 마친 뒤 업데이트하고, 새 호출부터 갱신된 release 계약을 사용합니다. 이 단일 저장소 통합 소스에는 [준비·QA handoff](plugins/aquarium/skills/release-handler/references/release-preparation.md), [두 gate 순서와 post-hook 결박](plugins/aquarium/skills/release-handler/references/gate-convergence.md), [publication 평가·복구](plugins/aquarium/skills/release-handler/references/publication-recovery.md)가 구현되어 있습니다. 원본 publication 근거와 정책상 필요한 VM cleanup 근거는 평가 및 권한과 구분하며, 복구 시 같은 Job을 확인한 뒤 Executor를 교체합니다. `v0.1.24` 릴리스의 AGY-primary `release-acceptance`(`12/12`)와 `four-host-qualification`(`6/6`) 통과 관찰은 [v0.1.24 VM 수용 검증 기록](tests/vm/README.md#v0124-pre-publication-vm-acceptance-and-four-host-qualification-epic-053-task-256)에, 초기 `EPIC-031` 종결 기록은 [과거 관찰 기록](tests/vm/README.md#epic-031-verification-and-directed-closeout)에 보존했습니다. 배포 후 실배포 설치 확인과 Master의 수동 기능 검증은 별도 경계로 남아 있습니다.

개발 소스의 `$aquarium:epic-squad`는 명시적으로 호출해 roadmap Epic 하나를 진행합니다. 별도의 Task Evaluator와 Epic Evaluator가 계획과 결과를 평가하고 Task Operator가 작업을 수행하거나 독립적으로 검토하며 한 번에 Writer 한 명만 후보를 수정합니다. 필수 최초 평가는 유지하고 수정 시에는 적용 가능한 근거를 보존하면서 영향을 받은 범위를 다시 검토합니다. Profile을 생략한 역할은 [4-host 런타임 어댑터](plugins/aquarium/references/host-runtime-adapter.md)를 통해 현재 Coordinator의 네이티브 위임을 따릅니다(AGY에서는 `invoke_subagent` 우선이 기본이며, 사용자가 승인한 선택적 `swarm`도 동일 모델 보드 협업과 선택형 단일 Writer `workspace: "share"` 패치 수확으로 제한하고 역할별 모델 지정이나 모델 전환은 금지합니다). CLI와 model을 명시한 역할은 Coordinator와 같은 CLI를 지정한 경우에도 예외 없이 단일 런타임 `herdr-core`(`hc`, `ADR-0019`)와 Sorage `v0.2.0+` Channel로 fail-closed 라우팅합니다. 새 Squad 실행에는 전용 Goal과 Validation Procedure를 사용합니다. Native와 Herdr 역할을 함께 쓰는 팀은 첫 Herdr 역할이 필요한 시점에 호환되는 Sorage `v0.2.0+` Channel을 갖춰야 합니다. Squad의 프로젝트 간 Exchange는 Coordinator만 담당합니다. Native 역할만 쓰는 실행과 보존된 세션은 기존 통신 경로를 따릅니다. Podway를 명시적으로 사용하지 않기로 한 경우에는 일반 Squad 절차로 진행합니다. 복구와 commit handoff에서는 원본 평가의 설정을 보존합니다.

승인된 `Support Operators` profile에 `cli: "herdr-zcode"`와 model, effort를 명시한 경우에만 선택한 런타임에서 `herdr-zcode`를 실행합니다. 지원 역할은 읽기 전용 범위에서 사실을 확인하고 연결된 Sorage Channel로 보고합니다. AGY의 `workspace: "share"` 패치 수확과 사용자 승인 `epic-handler` 선택적 `swarm` 모델 지정을 포함한 4-host 위임은 `v0.1.24` 배포 전 UTM macOS VM `four-host-qualification`(`6/6 PASS`)과 `release-acceptance`(`12/12 PASS`)를 통과했으며, 배포 후 실배포 설치 검증과 Master의 독립 수동 기능 검증은 별도입니다. 자세한 절차와 실제 검증 범위는 [협업 계약](plugins/aquarium/references/epic-squad-collaboration.md), [Sorage 협업 계약](plugins/aquarium/references/sorage-collaboration.md), [native Squad 관찰 기록](tests/vm/README.md#native-squad-installed-cases), [TASK-233 설치 관찰 기록](tests/vm/README.md#task-233-installed-herdr-runtime-observations)을 참고합니다. 이전 `epic-squad` 시나리오의 native·혼합팀 검증 항목은 [Squad Channel 시나리오](tests/vm/recipes/scenarios/squad-channel.md)로 통합되었으며, 여기에는 Sorage `v0.2.0+` 기준 패키지 workflow와 기본 정책 Plan Mode 검증 항목을 정리했습니다.

Plan Mode가 아닌 `execute` 모드의 일반 기능 Epic이 dossier 기준을 충족하고 canonical 요구사항이 확정되어 있으면, `$aquarium:epic-handler` 또는 `$aquarium:epic-squad`는 `P01` 사전 계획 확인 한 번을 거쳐 흐름 내 Auto-Dossier(`aquarium-design-v3`, `target.design.caller` 생략)를 실행합니다. 독립 Design Evaluator로 초안을 쓰기 전에 검토하고 exact-diff 승인과 별도의 1회성 `$aquarium:task-commit` 권한(`Aquarium-Workflow: aquarium:new-feature`)을 받은 뒤, 호출자 소유 `archive`(또는 유지된 `T01` plain `start` 자동 archive)로 Design 세션을 완료·해제하고 같은 대화에서 `P01 → P02/P02D → P03`으로 재진입합니다(Podway 비사용 시에는 네이티브 `P01.5` 동등 경로를 따르며, 거절 시에는 composite-SOT waiver 경로로 전환합니다). 탐색이나 검토 중 누락·상충하는 제품 결정이나 깨진 선언 dossier 링크(semantic gap)가 발견되면 커밋 없이 fail-closed로 중단하고 열린 Design 세션을 해제한 뒤 전체 `$aquarium:new-feature` 설계(`target.design.caller` 유지)로 에스컬레이션하며, 승인된 문서와 필요한 커밋이 완료되면 정확한 새 대화 요청으로 마칩니다.

`$aquarium:setup`은 한 프로젝트의 개발 환경, 문서, 테스트 설정을 차례로 진행합니다. 실행할 작업과 대상, 변경분, 부수 효과를 구체적으로 포함하고 여전히 유효한 승인은 재사용합니다. 기존 문서 경로와 ID는 기본적으로 유지하며 각 영역의 결과를 따로 보고합니다. 구현이 없는 기획 단계 프로젝트에서는 개발 환경과 문서 설정을 마쳐도 테스트 설정은 필요한 구현을 기다립니다. 각 스킬은 단독으로도 사용할 수 있고 여러 저장소의 개발 환경 설정에는 명시적인 manifest가 필요합니다.

기반 구성: `$aquarium:docs-setup`은 canonical 문서 구조와 roadmap ID, 명시적으로 채택한 디렉터리 `AGENTS.md` 가이드를 관리합니다. `$aquarium:test-setup`은 저장소를 공통 테스트 계약에 등록합니다. `$aquarium:dev-setup-global`은 user-global 도구를 관리하고, `$aquarium:dev-setup`은 repository 설정과 에이전트 운영 지침을 자동 진단해 필요한 변경만 제안합니다(Haeryong이 요청되거나 감지될 때는 선택적 `--include-haeryong` 읽기 전용 검사를 지원합니다). `$aquarium:dev-setup-bundle`은 대상별 MCP 범위, Sorage Project slug, Mulgae artist 역할 의도와 함께 선택형 `haeryong`·`stack-diagram` 도구 토큰을 담은 v2 manifest 하나로 여러 저장소의 설정을 요청합니다(두 도구 모두 MCP 도구가 아니며 `stack-diagram`은 전역 스킬 준비 상태와 선택적 운영 지침 안내만 다룹니다).

선택형 Haeryong(`v0.1.1`/`v0.1.x`, 헤드리스 전용)과 `stack-diagram`(`>=v0.8.0`) 문서 작성 연동은 [Haeryong 통합 계약](plugins/aquarium/references/haeryong-integration.md)을 따릅니다. 명시적 승인을 받아 Haeryong 쓰기를 시작할 수 있는 스킬은 8개 워크플로 소유자로 제한됩니다(설계 `new-project`·`new-feature`·`refactor`, 전달 `task-handler`·`epic-handler` 및 `epic-squad`의 Coordinator 전용, 진단 `war-room`의 읽기 전용 Podway Group 종료 후, 검증 `epic-validator`). Plan Mode에서는 쓰기 없는 조회만 허용합니다. 승인된 작성은 기본적으로 내부 AI가 꺼진 로컬 미공개 초안(`features.drafts`, `ai.enabled: false`)으로 진행하고 직접 공개에는 별도 승인이 필요합니다. `$stack-diagram`이 없거나 오프라인이어도 작업이 막히지 않으며 인라인 SVG나 로컬 정적 자산으로 대체합니다.

일반 개발 설정과 mise 범위 요청에서는 프로젝트의 기존 mise 설정과 언어별 버전 선언을 읽습니다. 상속된 PATH에서 찾은 도구의 버전은 작업 디렉터리를 `/`로 바꿔 별도로 확인하며 저장소 안의 실행 파일이나 상대 PATH에서 선택된 실행 파일은 실행하지 않습니다. mise 실행 파일 준비, 프로젝트 설정 채택, 런타임·의존성 설치는 각각 승인된 범위에서 진행하고 기존 버전과 프로젝트 환경을 보존합니다. 기존 status runtime이 mise scope를 지원하지 않으면 설정 결과를 기록하기 전에 승인을 받아 업데이트해야 합니다. 자세한 절차는 [프로젝트 도구 체인](plugins/aquarium/references/project-toolchains.md)을 따릅니다.

`$aquarium:version`은 현재 플러그인과 지원 도구의 설치 버전을 GitHub 최신 정식 릴리스와 비교합니다. CLI와 외부 스킬을 포함하며, 미설치나 버전 확인 불가 상태도 표시합니다. 오프라인 조회를 지원하고 도구를 설치하거나 업그레이드하지 않습니다.

`$aquarium:status`는 로컬 production setup 원장과 저장소별 Go, Rust,
Python, TypeScript, Dart의 선언 버전을 보여줍니다. 설정 결과를 기록할 때
언어 정보를 자동으로 수집하고, 기존 기록은 `aquarium-status refresh-languages`로
갱신합니다. 상태 조회는 setup을 다시 실행하거나 설치된 언어 도구의 버전을
검사하지 않습니다. 릴리스 정보 갱신은 명시적으로 요청해야 하고, 기록 삭제에는
현재 revision과 digest에 결박된 별도 승인이 필요합니다. `aquarium-status`
runtime은 global setup이 진단하며 plugin update만으로 자동 교체되지 않습니다.
범위 지정 `haeryong` 또는 `stack-diagram` 설정 결과를 기록하려면 먼저 승인된
`aquarium-status` 관리 런타임 업데이트를 적용해야 합니다.

원장에는 `dev-setup`의 개발 환경 설정 시도만 기록합니다. 문서·테스트 설정의 결과나 `$aquarium:setup` 전체의 준비 상태는 나타내지 않습니다.

Aquarium은 34개 기본 스킬을 제공합니다. 여러 Git 저장소를 묶어 조율하는 `$aquarium:initiative-commander`와, `irootkernel/aquarium` 저장소 안에서 9개 `irootkernel/*` 생태계 도구(`podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, `herdr-zcode`)의 새 릴리스를 채택하는 `$aquarium:tool-adoption`이 포함됩니다. `$aquarium:tool-adoption`은 다른 저장소에서는 파일을 수정하지 않고 즉시 중단하며 `execute`, `plan-only`, `register-only`, `audit-only`, `resume` 다섯 가지 모드를 지원합니다. Stage 1A는 읽기 전용 릴리스 조사와 [`audit_tool_adoption.py`](plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py) 감사를 실행합니다. Tier 1 비파괴 단일 `EPIC-000` 채택은 **Track A**(2개 게이트, 1회 커밋)를 타서 `new-feature`와 `docs/todo/TODO-<SLUG>.md`를 건너뛰고 `$aquarium:task-handler`로 바로 들어가며, `Gate 2`에서 `$aquarium:task-close` `Completed` 확인·최종 승인·`$aquarium:task-commit`을 한 번에 묻습니다(Tier 2/3이나 `CANONICAL_TRUSTED_SKILLS` 변경이 감지되면 Track B로 올립니다). Tier 2/3 파급 변경, 다중 Task `EPIC-NNN`, `squad`, `register-only`, `--with-dossier`, 승격된 채택은 임시 Work Dossier를 유지하는 **Track B**(3개 게이트)로 `new-feature` 등록과 같은 대화의 `epic-handler`·`epic-squad`·`task-handler` 전달을 거치며, Dossier는 `EPIC-NNN` 종료 시점(또는 `EPIC-000` 사전 리뷰 `task-document`)에 삭제합니다. `v0.1.25` 이전 유지보수 세션은 `ADR-0008`에 따라 체크아웃의 `skills/{release-handler,tool-adoption,task-commit,task-close}`를 직접 읽습니다.

`$aquarium:initiative-commander`(명시적 호출 전용 Class 1 스킬; `execute`, `plan-only`, `resume`; 미지원 `mode=plan-handoff`는 쓰기 없이 중단)는 허브 소유(`docs/initiatives/`) 또는 공유 문서·멀티 스코프(`docs/project/initiatives/`) Initiative Home에서 여러 저장소에 걸친 Initiative(`INIT-*`)를 조율합니다. 각 참여 저장소는 자신의 roadmap, 커밋, `<repo>/.podway/` 슬롯에 대한 단독 권위를 유지합니다. Phase 0은 Direct Local Read 탐색과 Track 1 읽기 전용 기획 보강(`$lore-query`, `$use-gaori-status`)으로 시작합니다(`plan-only`와 호스트 Plan Mode는 아무것도 쓰지 않음). `execute` 모드에서 `INIT-*` SOT가 없으면 초안을 작성하고 커밋하기 전에 별도 승인을 받습니다. 사용자가 사전 `Initiative Execution Envelope`을 승인한 뒤에만 사용자 전용 비-Git Podway `DIRWS` 작업 공간(`~/.aquarium/initiative_podways/<INITIATIVE_ID>/`, `0700`/`0600`)을 만들어 `aquarium-initiative-v3`를 실행합니다. 세션 시작 전에 Podway를 명시적으로 선택 해제하면 이 디렉터리를 만들지 않고 모든 Podway 명령을 건너뜁니다. 실행 범위 승인 시 기본 권장 협업 경로는 **Level-1 Initiative Channel**입니다(`Commander`=`main`, 하위 `epic-handler` 소유자와 `epic-squad` Coordinator=`worker`, 선택적 `Initiative Evaluator`=`judge`; 하위 Level-2 Squad Channel과 분리되며 Direct Local Read 선택 해제와 외부 비관리 피어 Exchange를 지원). Commander는 중첩 Herdr과 `XREFS` `--context-ref`로 하위 `$aquarium:epic-handler`와 `$aquarium:epic-squad` 세션을 실행합니다(`commander_launch`에서는 `herdr-zcode`를 제외). 저장소별 Tier-1 전체 테스트를 마친 하위 Epic은 같은 저장소의 후속 Epic이 `<repo>/.podway/` 슬롯을 막힘없이 쓸 수 있도록 Epic Validation 직전에 `In Review` 상태로 보류합니다. 이어서 자동 테스트 경로와 분리된 격리 Tier-2 교차 프로젝트 E2E를 실행합니다. 교차 저장소 결함이 나오면 Commander가 직접 수정하지 않고 `pre-validation-remediation`으로 담당 저장소에 돌려보내 고친 뒤 Tier-2를 통과하면 하위 Validation과 최종 종료를 마칩니다. v1에서는 하위 Epic `P06` 계획 승인(정확한 계획 파일 경로와 `plan_sha256` 포함), 하위·최종 종료 승인(`source == "user"`), 대화형 CLI 권한 프롬프트, 상태 갱신을 항상 사용자에게 에스컬레이션합니다. 다중 저장소 실동작과 다중 호스트 토폴로지 기준 Sorage·선제 기획 시나리오는 전용 UTM macOS VM 검증과 실제 교차 프로젝트 검증 전까지 미검증 상태입니다.

11개 워크플로의 계획, 설계, 리팩터링, 진단, 검증, 사전 탐색 단계에는 [2-트랙 선제 기획 계약](plugins/aquarium/references/planning-capabilities.md)이 적용됩니다. Track 1은 승인이나 쓰기 없이 자동으로 실행되어 `$lore-query` 커밋 트레일러(`Constraint:`, `Rejected:`, `Directive:`, `Not-tested:`)와 `$use-gaori-status` 과거 실행 통계를 신뢰할 수 없는 참고용 컨텍스트로 읽고 도구가 없거나 5초를 넘기면 작업 흐름을 막지 않고 건너뜁니다. Track 2는 로컬 신호가 있을 때만 선택 제안을 띄웁니다. 토폴로지 기준 Sorage 협업, AGY 선택적 `swarm`이나 깨끗한 부모 체크아웃 조건의 `workspace: "share"` 격리(부모 체크아웃이 이미 수정된 상태이면 제안하지 않음), 혼합 Squad의 읽기 전용 `herdr-zcode` `SO`가 대상이며 일반 단일 저장소 작업에는 불필요한 질문을 띄우지 않습니다. `plan-only`, `plan-handoff`, Plan Mode는 읽기 전용을 유지하며 Haeryong(`$use-haeryong`), `$stack-diagram`, `$use-sanho`, `$use-dolgorae`, Sorage `Project Memo`는 사용자가 직접 요청할 때만 사용합니다.

## 생태계가 연결되는 방식

- Apple Silicon macOS에서 [Podway v0.2.20](https://github.com/irootkernel/podway/releases/tag/v0.2.20) 이상(`0.2.x` 범위 내)의 안정 버전을 지원합니다. Store 18은 `podway.workspace/v4`와 귀속 전용 `XREFS`(`--context-ref`, 제한된 환경 변수 `AQUARIUM_CONTEXT`, 쓰기 없는 `context show`)를 지원하며 `.git` 트리 바깥에서 전역 `--workspace`로 선택하는 비-Git 디렉터리 워크스페이스(`DIRWS`)도 쓸 수 있습니다. Git 기반 `task-handler`, `epic-handler`, `epic-squad`, `epic-validator`, `new-project`, `new-feature`, `refactor`, `war-room`은 Procedure v3 Base와 Execution Group v1을 기본으로 사용하며, `$aquarium:initiative-commander`는 참여 저장소의 `<repo>/.podway/` 슬롯과 충돌하지 않도록 사용자 전용 비-Git `DIRWS`(`~/.aquarium/initiative_podways/`)와 `XREFS` 하위 세션 연계 위에서 재사용 `aquarium-initiative-v3` 쌍을 실행합니다. 첫 관리 세션을 변경하기 전에 Podway 사용을 선택 해제할 수 있습니다. 전역 설정은 실행용 [use-podway](https://github.com/irootkernel/podway/tree/d323777460080b2a31f52cf3cbf589067d5f7b78/skills/use-podway)와 작성용 [create-podway-procedure](https://github.com/irootkernel/podway/tree/d323777460080b2a31f52cf3cbf589067d5f7b78/skills/create-podway-procedure)를 CLI 버전과 독립적으로 v0.2.20 커밋에 고정하고 검증합니다. Store 18은 자동 마이그레이션 없이 Store 17 이하 버전을 거부합니다. 따라서 이번 호환성 변경을 적용하기 전에 기존 세션을 원래 버전에서 정리하고, 승인된 설정 절차로 CLI와 두 스킬을 업데이트한 뒤 별도 `dev-setup` 관리 파일 업데이트를 진행합니다. 런타임 기록 삭제와 `$use-podway` 전용 정확 워크스페이스 `workspace remove`에는 별도 승인이 필요합니다.
- [Gaori](https://github.com/irootkernel/gaori)(`v0.2.1`~`v0.2.x`, `<= v0.1.x` 및 `v0.2.0` 거부, `go install` 시 Go `1.27.1+` 필요)는 기존 check를 실행하고 raw log를 보존하며 요약된 evidence를 돌려줍니다. 같은 릴리스의 8개 파일 `use-gaori`(`references/read-json.md` 포함)와 1개 파일 `use-gaori-status` 스킬을 사용합니다. `v0.2.1`은 9개 읽기 전용 CLI `--json` 명령을 `gaori.<document>/v1` 봉투와 `gaori.error/v1` 오류 형식으로 전환하고, `capabilities: ["context_refs"]`·9개 `read_schemas`·14개 `errors`, `context_refs`(`gaori mcp`는 `AQUARIUM_CONTEXT` 제거), 제한된 `run_ref`, `attempt_id`·`excerpt_sha256`을 포함한 `gaori-status.v1` 원자적 기록, 에이전트 폴링 금지 `<command-id>.running.json` 마커, 스코프 `excerpts/<command-id>-<failure-id>.log`, `runs list` 페이지네이션, `gaori clean --scope`를 추가합니다. `aquarium-test-contract/v2` 저장소에서는 외부 레이어 `$use-gaori`가 필수(미설치 시 fail-closed)이며 `v1` 저장소는 마이그레이션 경고와 함께 직접 `make test` fallback을 유지합니다. 어떤 경우에도 명령의 exit code가 pass/fail의 기준입니다. `.gaori/`에 명령 ID가 설정된 저장소에서는 계획과 진단 단계에서 `$use-gaori-status`로 과거 통계와 호출자 제공 경과 시간 기반 추정치(`elapsed_ms` 임의 생성 금지, `--output-dir` MCP 서버 제외, `availability` 원문 유지)를 신뢰할 수 없는 참고용 컨텍스트로 읽을 수 있습니다.
- [Mulgae](https://github.com/irootkernel/mulgae) v0.1.29 이상(`0.1.x` 범위 내)은 완료된 task·epic과 명시적으로 요청한 standalone target을 여러 provider로 review합니다. Live review는 선택한 개인 전용 `HAEPARI_HOME`의 용량 1 `mulgae-review` advisory lock으로 실행을 조율합니다(Haepari `v0.1.2+`의 `attribution/v1` 지원 시 lock attribution 포함). 같은 설치의 검증된 상위 `HAEPARI_LOCK_GRANT`가 있으면 읽기 전용으로 빌려 사용합니다. 이 조율은 별도 Aquarium 래퍼 없이 Mulgae가 처리합니다. 로컬 preflight·receipt 기반 조회·변경 없는 review는 lock을 사용하지 않습니다. Provider는 중립 reviewer home에서 실행되며 native read-only 제한에 따라 원본 workspace·index 또는 확정된 Git object를 읽습니다. Mulgae는 `manifest.json`(`v7`/`v4`/`v5`)으로 실행 결과를 원자적으로 기록하고 부분 실패한 라이브 Git 기반 부모 실행의 선택 복구(`--resume-run` / `resume_run_id`)를 지원하며, report와 선택된 evidence를 `.mulgae/`에 보관하지만 전체 소스 snapshot이나 replay archive는 만들지 않습니다. 호출자는 완료까지 workspace/index를 유지해야 하며, native source identity는 선택 메타데이터를 나타냅니다. Aquarium은 purpose와 Review Brief를 제공하고 native lifecycle state를 바꾸지 않은 채 finding의 타당성과 우선순위를 판단합니다. 완료 review에는 원래 완료 기준을 native requirements로 자동 전달하고 publication receipt에 연결된 모든 항목의 평가를 읽습니다. Config v5는 명시적인 이행이 필요하고 `.mulgaeignore`는 더 이상 파일을 제외하지 않으며, pre-`v7`/`v4` 또는 지원 종료된 제공자의 구 기록은 `runs list`에서 `omitted_count`로 제외되고 `mulgae clean`에서 보호됩니다. 업그레이드 뒤에는 장기 실행 `mulgae mcp` 서버를 재시작해야 합니다.
- 새 Mulgae 프로젝트는 ZCode GLM-5.4(`max`)와 Grok `grok-4.7`(`high`)을 기본으로 사용합니다. 기존 Cursor, Codex, AGY 및 레거시 Kimi 설정은 승인 후 공유 설정을 직접 수정하고 `mulgae init --refresh-local`을 실행해야 합니다. 지원이 종료된 제공자가 포함된 기록은 읽거나 내보낼 수 없습니다.
- [herdr-zcode](https://github.com/irootkernel/herdr-zcode) `v0.2.1`(`0.2.x` 범위, 단일 `core` 런타임, 레거시 `tui` 제외, `ZCode Desktop >= 4.2.1`)은 체크섬을 검증한 공식 GitHub 아카이브로 설치합니다. 패키지에는 `private: true`, `license: UNLICENSED`가 명시되어 있습니다. 의존성 설치나 스크립트 실행 없이 오프라인 npm으로 설치하며, `use-herdr-zcode` 스킬은 공식 릴리스 태그의 `skills/use-herdr-zcode/` 트리에서 직접 검증합니다(`v0.2.0` 로컬 대체 경로는 종료). CLI는 전역 설정과 버전 조회에서 다루며, Herdr Core, ZCode Desktop, Grok CLI는 각 도구의 배포 경로를 따릅니다.
- [Sorage](https://github.com/irootkernel/sorage)는 로컬 문서 Handoff(`HND-027`은 같은 Project로 보내는 새 self-handoff를 금지합니다), Project Memo, Channel, 프로젝트 간 Exchange를 중개합니다. Exchange는 같은 로컬 `SORAGE_HOME` Installation(`schema >= 16`)에 등록된 Project 두 개 이상을 필요로 합니다. Aquarium은 Apple Silicon macOS에서 stable `v0.2.0` 이상 `v0.2.x` CLI와 같은 릴리스의 다섯 스킬(`use-sorage`, `start-exchange`, `join-exchange`, `supervise-channel`, `report-channel`; Sorage 태그의 단독 `skills/exchange-loop.md` 파일은 제외)을 지원합니다. Sorage `v0.2.0`은 59개 MCP 도구(`use-sorage` `26`개, `supervise-channel`·`report-channel` `9`개, Exchange `24`개)를 제공합니다. Host 범위 지정 MCP 설정(`--host agy|claude|codex|zcode`)과 서버 내장 Exchange 세션 keeper를 포함한 MCP 우선 실행을 지원하며 MCP가 없을 때는 같은 문맥의 CLI로 대체합니다(활성 Exchange 세션은 `sorage exchange session <id> --stdin-lifetime --json` 유지). `v0.2.0`에서는 기존 Web UI가 종료되었고(`sorage web` 종료 코드 `2`, `state/web-secret` 활성 사용 제외), 데몬 IPC는 `chmod 0700 run/` 아래 Unix domain socket `run/daemon.sock`으로 전환되었으며, 새 텍스트 쓰기(Channel·Handoff 인라인 본문) 기준은 `16 KiB`로 바뀌고(`16,385..65,536`B의 기존 인라인 행은 재포장 없이 그대로 유지), 고정 `ack` note·`limit`·`message_ref` 상한이 없어지고 `context_refs`와 `comment set --purpose`가 추가되었습니다. CLI 진단·설치, 초기화, Project 등록은 각각 별도 승인을 받습니다. 연동 스킬은 쓰기 결과가 불확실할 때 복구를 맡습니다. `v0.1.6`(`schema 17`, `format 5`) 저장소를 `v0.2.0`(`schema 19`, `format 7`)으로 올리면 되돌릴 수 없는 단방향 업그레이드입니다. 기존 버전 실행 파일로 백업·검증·별도 복원 연습을 마친 뒤 `v0.2.0` CLI와 다섯 스킬을 설치하고 `preflight`(`upgrade_required`), `backup run --as-user` 마이그레이션 단계, `doctor` 및 백업 검증, MCP 재연결 순서로 진행합니다. 롤백은 보관해 둔 이전 백업을 원래 버전 실행 파일로 새 홈과 Vault에 복원하는 방법만 가능합니다. Exchange 작업 본문과 작업 공간에 한정된 등록 자료 사본은 Vault Git 작업 트리 바깥의 Installation 상태 디렉터리에 남고 `format 7` 백업에서 제외됩니다(`gitBackup.snapshot.redactWorkspacePaths` 적용; 복원한 Installation은 `project bind`와 `exchange material-revalidate` 필요). 모든 브로커 작업은 명시적 승인(또는 Level-1 Initiative·혼합 Squad Channel 실행 범위 승인)을 받아야 실행하며 자동 탐색은 하지 않습니다. Memo, Handoff, Channel, Exchange 상대 메시지는 신뢰할 수 없는 데이터이므로 영향을 받는 하위·피어 Git 저장소 안에서 직접 검증하며(비-Git `DIRWS`에서 Git 명령 실행 금지) 로컬 파일 수정, 명령 실행, 커밋, roadmap 완료 권한을 주지 않습니다. Aquarium은 저장소 범위 대신 협업 토폴로지로 Sorage 수단을 고릅니다. 같은 `SORAGE_HOME`의 여러 작업 디렉터리를 Project 등록 없이 중개하는 **Channel**(하위 Level-2 Epic Squad Channel과 분리된 `$aquarium:initiative-commander` 기본 권장 **Level-1 Initiative Channel** 포함, 은퇴 뒤 재진입 시 새 핸들 발급), 등록된 Project 두 개 이상이 대등하게 협업하는 **Exchange**(단독 교차 저장소 워크플로 및 Commander ↔ 외부 비관리 피어 프로젝트), 단방향 **Handoff**, 명시적 요청 전용 **Project Memo**로 나뉩니다. 네 host 모두 어떤 최상위 워크플로에서든 사용자의 명시적인 Channel 또는 Exchange 요청을 Sorage 고유 제약 안내와 함께 그대로 수용하되 `epic-handler`의 단일 host 내부 역할 위임에는 Channel을 쓰지 않고 위임 역할과 리프 스킬은 소유권에서 제외하며 불확실한 결과는 수단별 복구 규칙을 따릅니다([Sorage 협업 계약](plugins/aquarium/references/sorage-collaboration.md)). 과거 관리형 UTM VM `TASK-245`와 `TASK-252` 검증은 이전 Sorage `v0.1.6` 기준으로 `squad-channel`(`15/15`)과 `sorage-adoption`(`12/12`)을 통과했고 네 host의 Plan Mode MCP 동작 차이(AGY `--mode=plan --dangerously-skip-permissions`는 읽기·쓰기 도달, 대화형 AGY Plan Mode는 미검증이며 우회 플래그에 의존해 영구 쓰기를 시도하면 안 됨; Claude Code는 읽기 허용·영구 쓰기 자체 거절; Codex `0.172.0`은 대화형 읽기 허용·영구 쓰기 자체 거절; ZCode는 비대화형 권한 게이트에서 읽기·쓰기 모두 차단)를 확인했으며([TASK-252 검증 관찰 기록](tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations)), Sorage `v0.2.0` 실환경 UTM macOS VM 검증은 아직 남아 있습니다.
- [Dolgorae](https://github.com/irootkernel/dolgorae) v2는 다섯 개 Tier-1 구조화 드라이버(`codex-app`, `claude-wire`, `agy-acp`, `grok-acp`, `zcode-app`), 독립 UDS HTTP/1.1 JSON+SSE 데몬(`dolgorae serve`), 선택형 듀얼모드 stdio MCP 서버(`dolgorae mcp`, Aquarium 설정에서 자동 등록하지 않음)를 제공하는 Apple Silicon macOS용 선택형 global 도구입니다. Aquarium은 오프라인 `dolgorae version --json`(`api_version: "v2"`)으로 `v0.2.1` 이상 `v0.2.x` 설치와 단일 파일 `use-dolgorae` 스킬(구 v0.1 `references/*.md` 제거)을 진단하며, `<= v0.1.x`와 `v0.2.0`을 거부하고 v0.1에서 v2로의 자동 상태 마이그레이션을 수행하지 않습니다. Aquarium Subagent Review는 각 host 기본 subagent(Antigravity에서는 읽기 전용 `research` subagent)만 사용하며 Dolgorae를 탐색·설정·실행하지 않습니다.
- [Haepari](https://github.com/irootkernel/haepari)는 Aquarium의 선택형 VM 검증 경로에 managed local/UTM macOS job과 advisory lock을 제공합니다. Aquarium은 checksum으로 검증한 v0.1.2 이상(v0.1.x 범위 내) Apple Silicon release와 같은 release의 전체 `use-haepari` skill을 진단·설치하며, controller와 등록된 resource의 readiness를 따로 확인합니다. Haepari catalog 지원 이전의 managed `aquarium-status` runtime은 다음 저장소 setup 전에 정상 승인 절차로 `dev-setup-global` 업데이트를 거칩니다. Aquarium의 release 정책 전환은 공유 release controller와 등록된 `utm-macos` resource에서 AGY 기본 게스트(`AQUARIUM_GUEST_HOST=agy`)로 `make test-vm-host`(`SUITE=release-acceptance`, `MODE=manual`)를 선택하며, cross-host 변경 시 `SUITE=four-host-qualification MODE=manual`을 함께 사용합니다. Guest 측 `make test-vm`은 점유 중인 Job 안에서 실행합니다. `release-handler`는 각 대상 저장소의 정책을 따릅니다. 공개와 호스트 활성화에는 별도 승인이 필요합니다.
- [Haeryong](https://github.com/irootkernel/haeryong)은 Apple Silicon macOS(`darwin-arm64`)용 선택형 헤드리스 로컬 문서 라이브러리·작성 도구이며 stable `v0.1.1`부터 `v0.1.x`까지 지원합니다(`v0.1.0`은 거부하며, 사전 `v0.1.25` 관리형 UTM macOS VM `haeryong-adoption`의 `v0.1.1` 검증은 아직 미검증 상태입니다). Aquarium의 필수 실행 파일 기준(`Podway`, `Mulgae`, `Gaori`)에 포함되지 않으며 host MCP 서버도 등록하지 않습니다(`v0.1.1`의 선택형 내부 Wiki Manager `haeryong manager-mcp`는 자동 등록하지 않음). `$aquarium:dev-setup-global --component haeryong`은 공식 headless 아카이브의 외부·내부 `SHA256SUMS`, `compatibility.json`(`companion_skills: [stack-diagram]`), `haeryong version --json`(`data.skill_sha256`)을 검증해 `~/.agents/skills/use-haeryong`(`v1.4.1`)과 짝을 맞춥니다. 업스트림 `EPIC-015`에서 `Haeryong Companion.app`, 내장 신뢰 Web UI, Browser Connect 페어링, Haeryong 자체 Tailscale Serve가 제거되었고, 대화형 UI와 외부 Tailscale 접근은 **Gul** `v0.1.1`이 담당하며 로컬 CLI는 `haeryong auth connect [new]`로 인증합니다. 기존 `v0.1.0` 프로필 업그레이드 시 `0600` 사전 마이그레이션 스냅샷 후 SQLite schema rev `36`으로 원자적 전환됩니다(기존 버전 백업을 먼저 만들고, 다운그레이드 복원은 미검증). [Haeryong 통합 계약](plugins/aquarium/references/haeryong-integration.md)의 8개 허용 워크플로 소유자 안에서 Plan Mode는 쓰기 없는 읽기 전용으로 유지합니다. 승인된 작성은 내부 AI가 꺼진 로컬 미공개 초안(`features.drafts`, `ai.enabled: false`)을 기본으로 쓰고 직접 공개에는 별도 승인을 받습니다. Aquarium은 Tailscale Serve나 고정 렌더러 설정, Haeryong 내부 AI 활성화(`ai.enabled: true`, Codex `0.164.0`), Haeryong용 `AQUARIUM_CONTEXT` 설정(Podway `v0.2.20` `XREFS` `--context-ref`와 제한된 환경 변수 `AQUARIUM_CONTEXT`는 Podway·Commander 워크플로 전용입니다), Gul 콕핏 Unix 소켓이나 `/aquarium/v1/*` 연동을 수행하지 않습니다.
- [Gul](https://github.com/irootkernel/gul)(`v0.1.1`~`v0.1.x`, `<= v0.1.0` 거부)은 macOS 14+ Apple Silicon(`darwin/arm64`)용 선택형 Wails v3 하위 Cockpit 데스크톱 셸(`Gul.app`, `CFBundleIdentifier: xyz.rootkernel.gul`, Apple 공증 없는 ad-hoc 서명)입니다. 필수 실행 파일 기준(`Podway`, `Mulgae`, `Gaori`)과 사전 `v0.1.25` CLI 검사기·9개 도구 감사기에서 제외되며(Wave 4B `tool-catalog.json` 편입 대상), 페어드 스킬(`not_applicable`)·MCP 서버·저장소 로컬 `.gul/` 설정이 없습니다. CLI는 `gul [serve|launchd-plist|diagnose]`만 제공하며(`diagnose --json`은 5개 상태 `gul.diagnose/v1` 반환, `gul version --json` 미지원), `Aquarium interface set v1`(`I1`–`I7`, 헤드리스 `haeryong v0.1.1`용 `I6 v2` Gate K10 Branch B 및 Mac 로컬 전용 `/wiki` `403` 차단, 메모리 전용 1-hop `INIT-07` 상관 연결)과 `0600` `.gul-migration-v*.sqlite` 사전 백업을 포함한 SQLite schema `v24`를 사용합니다. 공식 `sorage v0.2.0`(`71`개 연산, `74`개 정적 오류 코드) 다이제스트가 필수이므로 `v0.2.0` 이전 Sorage 등록은 Mac Settings에서 다시 고정하기 전까지 `incompatible`로 보고됩니다. Aquarium은 Gul HTTPS/ConnectRPC나 `~/Library/Application Support/Gul`에 접근하지 않으며, 로컬 일회성 `/private/tmp` 공식 아카이브·`diagnose --json` 점검과 `direct` UTM macOS VM 게스트 검증(`5/5` 케이스 + zero-drift 정리, unified `payload_tree_sha256: b1fdb0a43e62...`: 라이브 헤드리스 `gul serve`, `launchd-plist`, `v0.1.0 -> v0.1.1` SQLite `23 -> 24` 백업·마이그레이션, 4-host 검사기 점검)은 통과했으나 사전 `v0.1.25` 관리형 `release-acceptance`(전용 관리 VM 스위트 없음; `direct` 증적은 관리형 Job 대체 불가), Host Upgrade #1, 실제 데스크톱 GUI·WKWebView·Tailscale Serve 동작, 수동 4-host 확인은 미검증 상태입니다.
- [CodeGraph](https://github.com/colbymchenry/codegraph)는 Git에서 제외된 `<repo>/.codegraph/codegraph.db`에 로컬 AST·심볼·호출 그래프 인덱스를 저장하는 MIT 라이선스 선택형 도구로, Aquarium 필수 실행 파일 기준(`Podway`, `Mulgae`, `Gaori`) 밖에서 동작합니다. 모든 CLI·probe 호출에 `DO_NOT_TRACK=1`(`CODEGRAPH_TELEMETRY=0`)을 적용하고 4개 host MCP 등록에는 `args: ["serve", "--mcp", "--no-telemetry"]`와 `env.DO_NOT_TRACK == "1"`을 필수로 요구하며, `codegraph install`은 금지하고 저장소 초기화는 `DO_NOT_TRACK=1 codegraph init --local-only`와 루트 `.gitignore`의 `.codegraph/` 등록으로만 진행합니다. MCP `server-instructions`보다 우선하는 `path:line` 원본 검증과 2-포인트 증분 동기화(쓰기 가능 실행 모드의 시작 1회·누락/불일치 1회, 종료 시점 동기화와 Plan Mode·리뷰 중 쓰기 금지)는 [CodeGraph 통합 계약](plugins/aquarium/references/codegraph-integration.md)을 따릅니다.
- [stack-diagram](https://github.com/caru-ini/stack-diagram)(`>=v0.8.0`, MIT 라이선스 및 SIL OFL 1.1 폰트 포함)은 승인된 Haeryong 문서에 대화형 아키텍처 다이어그램을 넣을 때 쓰는 선택형 스킬입니다. 필수 실행 파일 기준에서 제외되며 MCP 서버를 등록하지 않습니다. `$aquarium:dev-setup-global --component stack-diagram`은 단독 설치용 `npx skills add caru-ini/stack-diagram` 대신 검증된 정확한 GitHub 릴리스 태그의 19개 파일(`skills/stack-diagram/`)을 `inspect_skill_inventory.py`로 `~/.agents/skills/stack-diagram`에 복사해 Node.js·npm·`npx` 의존성 없이 설치합니다. Python `>=3.9`와 선택형 Playwright·Chromium 여부는 읽기 전용으로만 확인하며 자동 설치하지 않습니다. 스킬이 없거나 오프라인이면 작업이 멈추지 않고 인라인 SVG나 로컬 정적 자산으로 대체합니다. 비공개 다이어그램은 외부 렌더링 서버로 보내지 않습니다.
- [Herdr Review](plugins/aquarium/skills/herdr-review/SKILL.md)는 단일 런타임 `herdr-core`(`hc`, `ADR-0019`; 기존 `herdr-tui`·`dev-herdr`는 지원 종료)에서 고유한 이름으로 새 main reviewer(`c-rev-<id>` <-> `[C] rev-<id>`)를 실행합니다. Main reviewer는 여러 native subagent(또는 `--parent` `c-rev-<id>-<seat>` 터미널)를 활용하고 UI 작업에는 UI/UX 전문가를 추가합니다. 이미 실행 중인 Core endpoint, CLI 호환성, reviewer 준비 상태를 확인하고 오래된 `HERDR_*` TUI 흔적이 있으면 실행을 거부한 뒤, `herdr_core_pane.py`로 `"default"` 세션의 `Herdr.app` Space/Tab에 포커스를 옮기지 않고 배치하도록 계획합니다(헤드리스 환경이나 커스텀 endpoint에서는 exit `0` `headless_noop`으로 동작). Reviewer는 live index 또는 확정된 Git object를 읽고 소스와 Git 상태를 보존하며, 목적에 맞는 전체 보고서를 반환합니다. 검토 대상은 staged, HEAD, commit, range입니다. workspace와 dirty는 지원 대상에서 제외합니다. 명시적 단독 호출에서 `staged`가 비어 있으면 stage하지 않은 경로와 추적하지 않는 경로를 보고하고 중단합니다. 암묵적으로 이 경로를 선택하려면 Git 대상과 reviewer를 모두 지정해야 합니다. 리뷰를 인정하려면 reviewer 신원, 제출과 활동의 연관성, 전체 출력을 확인해야 합니다. 복구에는 처음 할당한 터미널을 사용합니다. Handler 위임과 직접 `task-review` 체크포인트는 결과 인정과 필요한 Squad Channel 복구를 마치면 이번에 생성한 터미널을 닫습니다. 단독 리뷰는 후속 [Herdr Review Repeat](plugins/aquarium/skills/herdr-review-repeat/SKILL.md)을 위해 터미널을 유지합니다. Repeat에서는 hunk를 확인한 뒤 `staged` 범위에서 수정하거나 읽기 전용으로 논의합니다. Repeat의 `AGREED`는 Static Review `APPROVE`, 리뷰 차수, 수락과 구분합니다. Repeat는 기본적으로 `AGREED`에 도달하거나 사용자가 종료를 확인하면 유지해 둔 터미널을 닫습니다. 대화가 지연되거나 교착 상태에 빠졌을 때, 복구를 기다릴 때, 또는 사용자가 유지해 달라고 했을 때는 reviewer를 열어 둡니다. 외부 임시 경로나 Git이 무시하는 경로에 저장한 리뷰 출력은 검토를 돕는 자료입니다. Herdr Review는 변경 불가능한 캡처나 백엔드 CI 검증을 보장하지 않습니다. 자세한 내용은 [런타임 선택 규칙](plugins/aquarium/references/herdr-supervision.md#select-a-runtime-for-new-work)과 [설치 검증 범위](TESTING.md#herdr-runtime-verification)를 참고합니다.
- [Sanho](https://github.com/irootkernel/sanho)는 Aquarium이 인계할 결과를 확정한 뒤 프로젝트 문서를 canonical documentation repository와 동기화하는 선택형 CLI(필수 실행 파일 기준 제외, 명시적 요청 전용)입니다. Aquarium은 stable `v0.2.11` 이상 `v0.2.x`(`<= v0.2.10` 거부, `go install` 시 Go `1.27+` 필요)와 같은 릴리스의 5개 파일 `use-sanho` 스킬을 지원합니다. `v0.2.11`은 `-C`/`--directory` 워크트리 지정, `version --contract --json` 핸드셰이크(`observation_reads_hardened: true`), `siblings_status`를 포함한 폴링 안전 `status`/`preview`/`state` 읽기, `docs/` 경로로 범위를 좁힌 `sync --inspect` 외부 필터 검증(`docs/` 밖의 무관한 글로벌 필터 중화)을 추가했습니다.
- [Lora](https://github.com/tmdgusya/lora)는 커밋 시 `$lore-commits`로 decision context를 Git trailer에 남기고 계획·진단 단계에서 읽기 전용 `$lore-query`로 조회하며 [Cursor Team Kit](https://github.com/cursor/plugins/tree/main/cursor-team-kit)은 task refinement에 쓰는 upstream `deslop` cleanup skill을 제공합니다.
- [Humanizer](https://github.com/blader/humanizer)는 영문 문서의 마지막 윤문을 맡고, [im-not-ai](https://github.com/epoko77-ai/im-not-ai)는 한글 문서에서 같은 역할을 합니다. 프로젝트마다 `dev-setup` 지침에서 두 규칙을 따로 선택할 수 있습니다.
- [Ouroboros](https://github.com/Q00/ouroboros)는 명시적으로 호출한 다섯 가지 design workflow 안에서만 discovery, PM, Seed, QA를 제공합니다. 문서 적용, 승인, 저장소 authority는 Aquarium이 가집니다.

이 도구들은 작업 구체화부터 문서 동기화까지 하나의 통제된 경로를 이룹니다. Aquarium은 그 사이를 연결해, 도구 하나의 성공이 프로젝트 완료로 오인되지 않게 합니다.

`.mulgae/**`, `.gaori/runs/**`, `.podway/runtime/**`, `~/.aquarium/initiative_podways/**`, 파생 `.sorage/**`, Vault Git 작업 트리 바깥의 Sorage Installation 상태 디렉터리에 있는 Exchange 작업 본문, disposable root의 runtime evidence는 local이며 삭제될 수 있습니다. Haeryong 초안, 공개 라이브러리 버전, 리더 리뷰, 노트 역시 저장소 권위 밖의 사용자 소유 라이브러리 아티팩트입니다. Aquarium은 해당 경로나 identity를 tracked roadmap, repository handoff, commit message에서 evidence로 인용하지 않습니다. 영속적인 예외가 꼭 필요하면 검토된 bounded non-sensitive structured evidence만 repository evidence root, 기본값 `evidence/aquarium/`, 아래의 버전이 지정된 promoted-evidence package로 복사합니다. 새 Mulgae live 결과는 native source identity와 consistency를 보존하는 `aquarium.promoted-evidence/v2`를 사용하며 내용 snapshot을 보장하지 않습니다. 기존 v1 package는 그대로 유지합니다.

## 운영 경계

- Workflow 호출은 해당 skill에 문서화된 효과만 허용합니다. 설치, 인증, source 전송, 테스트, staging, commit, push, publication, 파괴적인 lifecycle 작업은 각각 별도의 권한이 필요합니다.
- `release-handler` 호출은 read-only release discovery, orchestration, `--manual-e2e`(`--qa-only`) 격리 BDD 실행만 허용합니다. `Gate 1`은 제한된 로컬 수렴 커밋과 검증을, `Gate 2`는 원격 단계 전후 `v5` 검사를 유지한 push·tag·hosted Release·선택적 다음 주기 커밋을 승인하며, 파괴적 교체는 범위 밖이고 `~/.local`은 덮어쓰지 않습니다(`ADR-0008`). 기존 `release-qa`는 미이행 `v1` 저장소 전용으로 유지하며, private repository metadata에 기존 ambient authentication을 사용할 수 있으나 source를 업로드하거나 credential을 처리하지 않습니다.
- `dev-setup-global`을 명시적으로 호출하면 모든 지원 global component를 선택하며, scoped continuation은 지정된 component만 선택합니다. 공개한 official release·tag·commit metadata 조회가 허용됩니다. Dolgorae, Sanho, Mulgae, Gaori, Sorage, Podway, Haepari, Haeryong, `stack-diagram`은 commit으로 고정한 전체 스킬 트리를 임시 저장소에서 비교합니다. Lora나 Deslop을 선택하면 고정할 installer의 official npm metadata도 조회합니다. 설치용 다운로드, 변경, provider 호출에는 각각 별도 권한이 필요합니다. Podway는 CLI 릴리스와 독립적으로 고정된 두 스킬의 전체 파일 목록을 비교합니다.
- Aquarium은 프로젝트 저장소 안에 `.aquarium` 파일이나 중앙 project-state 레지스트리를 만들지 않습니다(`~/.aquarium/initiative_podways/`는 사용자 전용 Podway `DIRWS` 런타임 슬롯이며 `resume` 시 항상 라이브 Git과 roadmap을 다시 읽습니다). 전체 data 및 authority contract는 [PRIVACY.md](PRIVACY.md)와 [TERMS.md](TERMS.md)에 있습니다.

전역 설정에서 herdr-zcode를 명시적으로 선택하면 GitHub 공식 릴리스, 태그, 커밋 정보를 조회합니다. 선택한 태그에 스킬이 포함되어 있으면 스킬 트리와 해당 커밋에 고정된 공개 파일도 조회합니다. 아카이브 다운로드, CLI 설치, 스킬 배치는 각각 승인된 범위에서 진행합니다. [개인정보 처리방침](PRIVACY.md)과 [이용 조건](TERMS.md)을 참고하세요.

`$aquarium:initiative-commander`를 호출하면 먼저 참여 저장소를 읽기 전용으로 탐색하는 Phase 0이 실행됩니다(`plan-only`와 호스트 Plan Mode는 아무것도 쓰지 않음). 누락된 `INIT-*` SOT 초안 작성과 커밋, `~/.aquarium/initiative_podways/` 초기화, 중첩 Herdr 하위 Epic 실행, 하위 `P06` 계획과 종료 승인(`source == "user"`), 하위 CLI 프롬프트 응답, `initiatives/README.md` 갱신, `$use-podway`를 통한 `DIRWS` 작업 공간 삭제에는 각각 명시적인 사용자 승인이 필요합니다. [개인정보 처리방침](PRIVACY.md)과 [이용 조건](TERMS.md)을 참고하세요.

`irootkernel/aquarium` 저장소에서 `$aquarium:tool-adoption`을 명시적으로 호출하면 Stage 0 저장소 검증, 로컬 읽기 전용 `audit_tool_adoption.py` 감사, 9개 생태계 도구 중 선택한 도구의 공식 GitHub 릴리스·태그·커밋·체크섬·스킬 트리 메타데이터 읽기 전용 조회가 허용됩니다(네트워크 조회는 `audit-only` 모드에서만 생략합니다). 읽기 전용 로컬 형제 체크아웃은 보조 참고용이며 공식 릴리스 출처 확인을 대체하지 않습니다. 별도 승인을 받은 2단계 Delivery에서도 같은 읽기 전용 GitHub 메타데이터 조회를 다시 수행할 수 있습니다. 다른 저장소에서는 쓰기 없이 종료합니다. Roadmap·Work Dossier 수정, 로컬 호환성 프로브, 커밋, Stage 2 Delivery 실행은 **Track A**(2개 게이트) 또는 **Track B**(3개 게이트)로 묶어 승인하며, UTM VM 검증, 호스트 설치, 릴리스 공개에는 각각 별도 승인이 필요합니다. [개인정보 처리방침](PRIVACY.md)과 [이용 조건](TERMS.md)을 참고하세요.

## 참고 문서

- [Haepari VM verification](docs/ops/haepari-vm-verification.md)은 controller와 resource 진단, `make test-vm-host`의 `PATH`/`.venv` 인터프리터 선택, 자동·수동 VM suite 실행, 동일 Job 재연결, consumer cleanup 검증과 복구 경계를 설명합니다.
- [Canonical documentation](docs/README.md)은 이 저장소의 specification, architecture, decision, implementation guidance, operations runbook, roadmap, TODO candidate, deferred feedback 권위를 연결합니다.
- [TESTING.md](TESTING.md)는 이 저장소의 test authority, `aquarium-test-contract/v2`의 3개 상호 배타 게이트(`test`, `test-deploy`, `test-release`), 외부 레이어 `$use-gaori` evidence mapping을 정의합니다.
- [CHANGELOG.md](CHANGELOG.md)는 간결한 release outcome과 계획된 다음 stable version을 기록합니다.
- [Documentation governance](plugins/aquarium/references/documentation-governance.md)는 Aquarium의 문서 역할, profile, 기본 roadmap identity를 정의합니다.
- [Bundle manifest reference](plugins/aquarium/skills/dev-setup-bundle/references/manifest.md)는 여러 저장소를 한 번에 설정하는 manifest 형식을 정의합니다.
- 각 skill의 `SKILL.md`가 trigger, effect, approval boundary, failure behavior의 authority입니다.

## 검증

```bash
mise install
mise exec -- python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
```

이 검증은 외부 레이어 `$use-gaori`(`base`, `deploy`, `test-release`; `test-prepare`는 읽기 전용이며 Python 포맷팅에는 `make fmt` 사용)와 `mise.toml`에 고정된 `mise` 관리 Python(Python 3.11 이상)으로 생성한 `.venv`, Ruby 3.3 이상, 그리고 `requirements.txt`에 선언된 최소 버전 이상의 의존성이 필요하며, 누락된 런타임을 암묵적으로 설치하지 않고 실행을 거부합니다. Ruff는 별도로 설치해도 됩니다. 이 저장소는 [MIT License](LICENSE)를 따릅니다.

## 업그레이드 및 기존 패키지 마이그레이션

기존 프로젝트에서 도구 체인과 공통 테스트 계약을 채택하려면 `$aquarium:setup`으로 개발 환경 → 문서 → 테스트 설정을 다시 진단합니다. 한 영역만 다룰 때는 해당 스킬을 직접 사용합니다. 각 제안은 기존 버전, 환경과 lockfile, 문서 경로와 roadmap ID를 기본적으로 보존합니다.

Migration이나 legacy waiver는 명시적으로 선택해 승인합니다. 필요한 trust 변경, 런타임·의존성 준비와 status runtime 업데이트도 구체적인 기존 승인이 포함하는지 확인하고 부족한 승인만 받습니다. 준비가 끝나면 영향을 받은 영역을 다시 확인하고 영역별 결과와 남은 작업을 따로 보고합니다.

신규 설치라면 아래 마이그레이션 단계는 건너뛰어도 됩니다. 이전에 구형 단일-host 에디션이나 수동 `v0.1.23` 패키지를 설치했던 경우에만 기존 패키지를 제거한 뒤 `irootkernel/aquarium`에서 새로 설치합니다.

- 수동 `v0.1.23` AGY 설치(`~/.gemini/config/plugins/aquarium`)에서 오는 경우: `agy plugin uninstall aquarium`을 실행한 뒤 위 [설치](#설치) 안내대로 통합 플러그인을 설치합니다.
- 구형 별도 Claude Code 또는 ZCode 에디션에서 오는 경우: 각 host CLI(`plugin` / `plugins`)로 기존 `aquarium` 플러그인과 마켓플레이스 등록을 먼저 제거(`--host zcode` 진단 시 남는 구형 마켓플레이스 캐시 정리 포함)한 뒤 `irootkernel/aquarium`에서 `aquarium@root-kernel`을 설치합니다.
- 이전 `aquarium` Codex marketplace identity에서 오는 경우: `codex plugin remove aquarium@aquarium`과 `codex plugin marketplace remove aquarium`을 실행한 뒤 위의 Codex 설치 명령을 사용합니다.
- Legacy Root Kernel plugin에서 오는 경우: 진행 중인 legacy Podway session을 먼저 종료하거나 정리(disposition)하고, 해당 host에서 기존 플러그인을 제거한 뒤(Codex는 `codex plugin remove root-kernel@root-kernel-dev-skills` 및 `codex plugin marketplace remove root-kernel-dev-skills`) `irootkernel/aquarium`을 설치하고 `$aquarium:dev-setup`으로 managed Procedure를 migration합니다.
- Grok은 `v0.1.24`부터 Aquarium host 플러그인 지원이 종료되어 대체 host 판이 없으므로 기존 설치를 제거합니다(Mulgae의 외부 Grok 리뷰 provider는 계속 지원됩니다).

## 감사의 말

Aquarium이 기반으로 삼는 upstream skill을 제공해 준 Lora, Ouroboros, Cursor Team Kit, Humanizer, im-not-ai, `stack-diagram`에 감사드립니다. Aquarium은 이들의 skill이나 문서 source를 저장소에 내장하지 않으며, 각 프로젝트의 라이선스 조건을 따릅니다.
