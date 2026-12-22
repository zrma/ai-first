# Compatibility

## 빈 TODO 디렉터리 검사

1.12.1부터 standalone 검사는 작업 트리에 빈 `docs/todo-*` 디렉터리가 남으면 실패한다.
완료한 작업의 빈 디렉터리만 `rmdir`로 제거한다. 검사기는 파일이나 링크를 삭제하지 않는다.
빈 디렉터리는 새 clone에 나타나지 않으므로 로컬에서 검사한다. 선언과 lock 스키마는 유지한다.

## 승인된 북마크 정리

1.12.0은 `vcs-closeout`의 `audit`과 `finish`에 선택형 `--retire-bookmark`를 추가한다.
기존 명령과 기본 보호 규칙, 세션 스키마는 유지한다. 이전 버전에서 시작한 세션도
재사용할 수 있다. 정리할 이름과 대체 커밋의 검증 조건은 [VCS 절차](VCS_CLOSEOUT.md)를 따른다.

## 변경 범위 검사

1.11.0은 검증 설정에 선택형 `[[scopes]]`를 추가한다. 기존 binding과 전체 실행은
유지한다. 이전 실행기는 새 필드를 거부하므로 핀과 생성물을 함께 올린 뒤 사용한다.
자동화에서 범위 통과와 전체 통과를 구별하는 방법은 `docs/VERIFICATION.md`를 따른다.

## Version axes

AI-first v1은 서로 다른 compatibility 축을 명시적으로 분리한다.

- `framework_version`: semantic versioning을 따르는 core/profile/tool release.
- `.ai-first.toml`의 `schema_version`: 선언 형식의 parser contract.
- `.ai-first.lock`의 `schema_version`: standalone verification contract.
- harness Structure ID: generated 문서의 공통 interface contract.

`framework_version` major가 바뀌거나 schema/Structure ID가 바뀌면 소비 저장소는
명시적인 migration과 전체 repository-native gate를 실행해야 한다. minor는
backward-compatible capability, patch는 contract를 바꾸지 않는 수정만 허용한다.

framework `1.5.0`은 spec 정립과 artifact 전환의 완료 계약을 보강한다.
선언/lock schema version 1과 `ai-first-harness-v1`, GPT-6 Astra profile을 유지한다.
기존 archive를 기계적으로 금지하지 않고 지식 이관 이후 명시적인 보존 필요를
판단하게 한다. application runtime model, endpoint와 tool contract는 변경하지 않는다.

stable 소비 저장소는 versioned release를 pin하고 repository별 update transaction으로
올린다. signed annotated source와 저장소별 terminal evidence를 검증한다.
현재 publication 상태는 `docs/HANDOFF.md`가 소유한다.

`1.6.0`은 기존 spec·검증·이관 계약을 의도 기반 변경 리뷰로 구체화하는
release다. 의도 정보, 기준 변경 검토와 리뷰 참조의 예시는
`docs/WORK_LIFECYCLE.md`에 있다. 선언/lock schema version 1, harness Structure ID와
기존 native packet 형식을 유지하며 새 parser 필드, 중앙 readiness 명령 또는 PR
사용을 요구하지 않는다. 공통 guidance는 합성 결과에 포함되므로 중앙 문서가 없어도
소비 저장소에서 동작한다. 기존 heading과 출력 역할을 유지하는 범위이며 새 필수
형식을 도입한다면 별도의 compatibility/migration 판단이 필요하다.

출시와 소비 저장소 적용 상태는 `docs/HANDOFF.md`가 소유한다. 지침의 합성·구조
검증을 agent 행동 개선의 실측 evidence로 해석하지 않는다.

소비 저장소의 concise routing gate는 공통 생성 본문과 repository-owned overlay의
소유 경계를 구별할 수 있다. 고정 framework 본문의 무결성은 source/render/standalone
검증으로 확인하고, native routing의 기존 예산은 그대로 보존한다. 전체 문서 크기를
자동으로 제한하던 정책과는 구별하며 source 갱신의 diff review를 생략하지 않는다.

## Review precision compatibility patch

`1.8.2`는 `1.8.1`의 Sol 보완을 유지하며 기존 리뷰 계약의 테스트 기대값과 교정 적용
범위를 명확히 한다. 두 generated entrypoint에 전달되며 새 skill/runtime/schema,
필수 장부·필드·검사 횟수나 profile 선택 변경은 없다. 기대값은 원래 요구·계약에서
정하고 변경할 결과와 유지할 동작을 함께 확인한다. 교정은 같은 산출물·기능의 같은
원인에 적용하며 새 선호·범위 변경과 기존 누락을 구분한다. 실제 재작업 감소는
실측하지 않았다. signed source pin과 generated artifact를 함께 갱신한다.

## Sol guidance compatibility patch

`1.8.1`은 기존 Sol baseline의 API migration 안내를 보완한다. cache TTL/과금,
effort update의 standard single-agent/compaction 제약, Ultrafast/data residency와
endpoint별 logprobs 제거를 명시한다. core, runtime, schema/Structure ID, profile
선택과 native lifecycle은 유지하며 capability나 비용을 자동 활성화하지 않는다.
소비 저장소는 release pin과 generated artifact를 함께 갱신한다.

## GPT-6.1 Sol guidance update

`1.8.0`은 `openai-agent-guidance` baseline을 GPT-6.1 Sol로 갱신하는
backward-compatible minor다. 공식 model page의 reasoning effort와 Responses tool
calling 제약을 반영하고, family prompting 지침은 Astra 관측에서 나온 시작점임을
명시한다. Sol의 행동 개선이나 cost/quality 효과는 실측하지 않았다.

core, schema/Structure ID, CLI, renderer/runtime과 optional profile 선택을 보존한다.
소비 저장소는 기존 overlay·native lifecycle·active work를 유지하며 version/source pin과
generated artifact만 갱신한다. application runtime migration은 별도 범위를 정한다.
현재 release/adoption 단계는 `docs/HANDOFF.md`가 소유한다.

## Renderer maintenance patch

`1.7.3`은 렌더러 내부 책임과 테스트·상태 문서 구성을 정리한다. 선언/lock schema 1,
Structure ID, CLI와 profile 선택을 유지한다. version 표기와 framework source digest를
제외한 generated 지침·runtime은 유지되며 소비 저장소의 native script나 overlay를
변경할 필요가 없다. signed release pin과 generated artifact를 함께 갱신한다.

## Cumulative review clarification

`1.7.2`는 기존 변경 리뷰 계약의 범위·근거·누적 finding 추적을 구체화한다.
고정 snapshot과 범위, 후발 지적의 기원 구분을 core generated 지침에 포함하므로
중앙 lifecycle 문서 없이도 소비 저장소에서 읽을 수 있다. 선언·lock schema와
Structure ID, native 형식·권한·profile 선택·runtime은 유지한다. 별도 장부나 고정
리뷰 횟수를 강제하지 않으며 실제 누락률 감소는 아직 측정하지 않았다.

## Request-scoped startup routing

`1.7.1`은 상세 문서 탐색을 요청 조건에 연결한다. 적용되는 agent 지침과 정체성·권한·공개
경계는 항상 유지하고, 변경 작업의 필수 native gate와 local closeout은 보존한다.
선언·lock schema, runtime과 profile 선택은 바뀌지 않는다. 소비 저장소의 고유 탐색
안내는 overlay가 소유하며 충돌이 확인된 부분만 해당 저장소에서 조정한다. 실제
문서 읽기·token·시간 절감은 미측정이다.

## Optional verification capability

`1.7.0`는 `verification` profile을 선택할 때만 runtime/skill output 세 개를 추가한다.
선언·lock schema 1과 기존 output role은 유지한다. 미선택 소비자는 새 binding을 만들
필요가 없다. 선택한 소비자는 작은 repository-owned argv/coverage binding을 사용하며,
존재하는 binding은 lock의 input이 된다. native manifest/readiness schema는 변경하지 않는다.

공통 interface assertion은 standalone checker가 소유한다. 기존 native script의 중복 pin은
최초 migration에서 한 번 위임하고 제품 검사와 publication 호출을 유지한다. 이후 버전과
profile 변경은 선언/lock/generated output으로 검증한다. collision과 opt-out 보존 규칙,
report contract는 `docs/VERIFICATION.md`가
소유한다. verification은 선택형 보조 기능이다. 기존 native 명령 하나로 충분한 작업에 새 실행 단계를
강제하지 않는다. work-coordination은 실험적 opt-in이며 소비 저장소 갱신 시 자동 선택하지 않는다.

## Optional work coordination

`work-coordination`은 `verification`을 요구하며 `.ai-first/work.py`와 `ai-first-work`
skill/metadata 세 output을 추가한다. runtime은 Python stdlib, Git과 jj를 사용한다.
실제 검증한 jj 버전은 `0.45.1`이다. native Git worktree registration이 필요한 저장소에는
이 clone 방식의 지원을 주장하지 않으며 gate를 생략하지 않는다.

최초 contract는 독립적인 literal path ownership, private state schema 1과 Codex host를
통한 packet 실행이다. 다른 host의 spawn/cancel API 지원, 순서 의존 작업의 scheduler와
자동 cleanup은 포함하지 않는다. 상세 상태와 재개 계약은 `docs/WORK_COORDINATION.md`에 있다.
기존 profile 미선택 소비자는 변경되지 않는다.

## Optional VCS closeout

`1.9.0`은 `vcs-jj`를 요구하는 선택형 `vcs-closeout`과 `.ai-first/vcs.py`를 추가한다.
선택 시 standalone gate에 history 검사만 연결하며 local closeout은 별도로 실행한다.
기존 병합 이력은 repository-owned ancestor checkpoint로 보존할 수 있다. 미선택
소비자는 바뀌지 않으며 schema 1과 Structure ID를 유지한다. 기존 native 명령과
release/WIP를 보존한다. 당시 사용법과 이후 로컬 workflow 전환은 `docs/VCS_CLOSEOUT.md`가 소유한다.

## Local workflow v1.10.0

`1.10.0`은 같은 선택형 VCS runtime에 start/resume/own/integrate/finish를 추가한다.
기존 CLI와 schema/Structure ID는 유지하고 generated agent 지침에서 실제 변경 작업에
실행을 연결한다. state는 checkout 밖 private 파일이며 중앙 서버나 새 package가 필요 없다.
기존 native start/finalize는 유지하고 세션이 있으면 공통 검사를 호출한다.

기존 자동 standalone history 호출과 CI 후보 환경 변수 binding은 제거한다. 소비 도입은
이 목적만으로 추가했던 CI env/fetch-depth 변경을 걷어내고 제품 고유 CI 설정은 유지한다.
일반 standalone은 무결성 검사이며, 로컬 통합·마감은 명시적 실행이다. 기존 tag/release,
WIP와 도입 이전 merge checkpoint는 보존한다. 실행 계약은 `docs/VCS_CLOSEOUT.md`를 따른다.

## Shared hook residue patch

`1.10.1`은 작업 사본에서 package prepare를 실행할 때 공통 Git hook에 임시 경로가
남는 실제 종료 문제를 보완한다. finish와 기존 retired-path 검사는 hook 본문·symlink와
hooksPath의 직접 참조를 거부한다. hook을 실행하거나 자동 복원하지 않으며 native
canonical 설치 절차를 사용한다. 기존 CLI/schema, profile 선택과 release는 유지한다.

## Source identity

`1.10.5`는 verification 프로필의 검증 지침을 보완한다. 같은 사례에서 조건만
바꾸어 변경 대상과 유지할 동작을 확인하고 검증하지 못한 조건을 명시한다.
기존 프로필 선택, CLI와 스키마를 유지한다.

`1.10.4`는 `openai-agent-guidance` 기준을 GPT-6.3 Astra로 갱신한다.
Pro·Ultrafast 전환과 고정 추론 강도 및 지속 추론의 설정 차이를 설명한다.
schema, CLI, profile 선택과 제품 실행 설정은 유지한다. 소비자는 release pin과
생성물을 함께 갱신한다.

`1.10.3`은 선택형 verification 스킬에 framework 갱신 검증 절차를 추가한다.
고정한 source의 생성 결과, 소비 저장소의 standalone 검사, 제품별 native gate를
확인한다. 출고를 포함하면 framework source와 소비 저장소의 원격 revision에
각각 해당하는 CI 결과를 대조한다. 기존 schema, runtime과 profile 선택을 유지한다.

`1.10.2`는 `openai-agent-guidance`의 GPT-6.2 Sol 기준을 배포한다. Responses의
대화 prefix와 `instructions` 배치, 캐시 과금, compaction 및 서비스 리전 조건을
갱신했다. schema 1, Structure ID, CLI, runtime과 기존 profile 선택을 유지한다.
소비자는 release pin과 생성물을 함께 갱신한다.

`.ai-first.toml`은 framework source를 다음 중 하나로 고정한다.

- `development`: revision 없음. framework 자체 개발과 local experiment 전용.
- `commit`: full lowercase 40-character commit SHA. checkout `HEAD`, clean state와
  일치해야 한다.
- `release`: stable `vMAJOR.MINOR.PATCH` annotated Git tag. tag가 가리키는 commit,
  checkout `HEAD`와 clean state가 모두 일치해야 한다.

lock은 선언된 source revision과 검증된 `source_commit`을 함께 기록한다. release tag
이동이나 다른 checkout에서의 합성은 fail-closed 한다.

standalone checker는 tracked config/input/output과 lock metadata의 내부 정합성을
검증한다. 외부 Git tag·commit의 실제 identity와 서명은 release source checkout과
publication 검증이 소유하며 standalone 결과만으로 재검증됐다고 주장하지 않는다.

## Canonical v1 distribution

v1의 canonical distribution은 public source checkout이다. package registry와
standalone binary는 필수 경로가 아니다.

소비 저장소 update는 기본 working copy 밖의 VCS-isolated checkout에서 수행한다.
framework checkout은 public annotated release tag에 고정하고 소비 선언을 다음처럼
갱신한다.

```toml
schema_version = 1
framework_version = "1.8.2"
source_kind = "release"
source_revision = "v1.8.2"
```

그 checkout의 CLI로 render/check한 뒤 standalone check와 repository-native gate를
실행한다.

```sh
<framework-checkout>/scripts/ai-first render --repo <consumer-repo>
<framework-checkout>/scripts/ai-first check --repo <consumer-repo>
python3 <consumer-repo>/.ai-first/check.py
```

generated artifact는 계속 tracked 상태로 남으므로 framework checkout은 consumer의
일상 실행 dependency가 아니다.

## Compatibility promise

- v1.x는 schema version 1 선언과 lock을 읽는다.
- core permission, evidence와 privacy contract는 minor/patch에서 약화하지 않는다.
- profile 제거, output 의미 변경과 required field 추가는 major migration이다.
- additive profile과 optional metadata는 minor에서 추가할 수 있다.
- repository overlay와 native gate는 framework update가 덮어쓰거나 우회하지 않는다.

## 추가 capability의 시작 조건

package registry, standalone binary는 반복되는 installation friction이 확인될 때
검토한다. language/toolchain profile은 둘 이상의 독립 소비 근거가 있을 때,
adoption scaffold 확대는 반복되는 수동 overlay 오류가 확인될 때 검토한다.
현재 이 가능성 자체를 active milestone로 취급하지 않는다.

별도 VCS profile, opt-in 종료 hook, optional lifecycle namespace·terminal vocabulary와
native gate 선언 확장도 실제 소비 요구나 반복 실패가 확인되면 범위와 compatibility를
별도 평가한다. 기존 구조를 미리 일반화하거나 종료 hook을 기본 설치하지 않는다.

## Local closeout audit

`1.10.6`은 선택형 VCS 마감 절차에 `audit`과 `audit-batch`를 추가한다. 종료 시
당시에는 미출고 후보의 단일 북마크를 자동 보존했다. `1.10.7`은 새 보조 북마크를
기본 거부한다. 기존 보존 절차는 시작 전에 `[vcs].allow_extra_bookmarks = true`를
설정하고 보존 이름을 명시해야 한다. 기존 종료 기록의 예외도 재감사 시 거부될 수 있다.
검증의 `--summary`는 기본 JSON과 종료 코드를 유지하는 선택형 표시 방식이다.
 이전 세션은 경고 후 재개할 수 있다.
기존 선언과 lock 스키마는 유지한다. 자세한 절차는 `docs/VCS_CLOSEOUT.md`에 있다.
