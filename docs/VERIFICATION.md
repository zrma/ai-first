# Verification workflow

`1.7.0`의 선택형 `verification` profile은 공통 실행 도구와 검증 스킬을 배포한다.
native runner를 하나의 명령으로 연결하고 실행 결과와 source freshness를 공통 형식으로
처리한다. 제품별 acceptance와 native lifecycle은 repository가 계속 소유한다.

## 변경 범위별 검증

기준은 작업 시작 전에 확인한 통합 대상의 전체 커밋 ID다. 여러 커밋을 출고할 때
마지막 커밋의 부모만 사용하면 앞선 변경이 누락된다. 기본 작업 공간의 jj 예시는 다음과 같다.

```sh
base=$(jj log -r main --no-graph -T commit_id)
python3 .ai-first/verify.py --plan --base "$base" --summary
python3 .ai-first/verify.py --run --base "$base" --summary
```

기존 `[[checks]]`에 저장소의 가벼운 검사도 등록하고 아래처럼 정확한 경로와 검사
ID를 연결한다. 아래 예시는 기존 `native-check`가 있는 저장소에 추가하는 설정이다.

```toml
[[checks]]
id = "interface"
argv = ["scripts/check-agent-harness-interface.sh"]
coverage = ["생성물 무결성, 하네스와 공개 경계"]

[[scopes]]
paths = ["AGENTS.md", "docs/agent-harness.md", ".ai-first.lock"]
checks = ["interface"]
```

- 변경된 각 파일과 겹치는 모든 규칙의 검사 합집합을 선언 순서대로 실행한다. 디렉터리
  또는 glob을 암묵적으로 허용하지 않는다. 제품 문서는 저장소의 링크 검사, 제품 코드는
  영향이 확인된 테스트를 연결한다. 범위가 불확실한 경로는 등록하지 않는다.
- 직접 조상 또는 그 이전 조상의 40자리 소문자 SHA와 현재 작업 내용을 비교한다.
  Git은 미추적 파일도 포함하며 jj는 스냅샷에 포함된 파일을 사용한다. 이름 변경 전후를
  모두 고려한다. 기준 누락, 빈 차이, 조회 실패, 규칙 없는 경로와 혼합 변경은 전체로
  돌아간다. binding과 CI workflow는 좁은 규칙에 등록할 수 없다. 잘못된 설정은 오류다.
- 릴리스와 전체 검사는 `--base` 없이 실행한다. CI에서는 push 이전 SHA 또는 PR의
  기준 SHA가 유효한 경우에만 범위를 줄인다. 저장소 자체의 필수 출고 검사는 유지한다.
- `scoped_passed`는 선택된 필수 검사 통과(종료 코드 0)다. 제외 항목은 `scope.excluded`와
  `not_run`으로 남긴다. 전체 통과는 `passed`다. 수동 `--select`와 혼용하지 않는다.
  저장한 보고서를 읽을 때 기준과 현재 규칙으로 범위를 재계산한다. 보고서 자체는
  인증된 증명이 아니므로 원래 기준과 대상도 대조한다.
- 같은 프레임워크 릴리스의 전체 검사는 해당 소스에서 한 번 수행한다. 소비 저장소는
  서명된 핀, 생성물, 하네스와 자체 검증 범위를 각각 확인한다. 여러 저장소에 걸쳐
  무거운 로컬 검사는 한 번에 하나씩 실행한다.

## 검사 결과 읽기

`python3 .ai-first/verify.py --run --summary`로 전체 판정과 검사별 결과·범위를 확인한다.
`--plan --summary`는 실행 전에 명령과 범위를 보여 준다. `--report FILE --summary`는
저장한 결과의 유효성을 다시 확인한다. 옵션을 생략한 stdout과 `--output` 파일은 JSON이다.
수동으로 일부만 실행하면 나머지는 미실행이며, 소스가 바뀌면 개별 검사가 통과해도 결과는 무효다.

`ai-first-verify`는 에이전트의 검증 절차다. 실행기는 `verification.toml`에서 검사 이름과
실행 명령을 읽는다. 예를 들어 `native-check`는 기존 명령 하나에 붙인 이름이다.

## 설치와 연결

기존 `.ai-first.toml`의 `profiles` 배열에 `verification`을 추가하고, 선택한 framework
source의 `scripts/ai-first render --repo <consumer-root>`를 실행한다. 다음 세 파일이
lock의 generated output으로 관리된다.

- `.ai-first/verify.py`: 중앙 CLI와 같은 stdlib runtime
- `.agents/skills/ai-first-verify/SKILL.md`: 요청 시나리오와 검증 증거의 대조 절차
- `.agents/skills/ai-first-verify/agents/openai.yaml`: skill discovery metadata

소비 저장소 루트에서 다음 순서로 연결한다.

```sh
python3 .ai-first/verify.py --plan
python3 .ai-first/verify.py --bind native-check
```

`--plan`은 binding이 없으면 후보를 출력한다. 후보의 native 명령·모드·side effect와 현재
작업 권한을 확인한 다음 선택한다. `--bind`는 `.ai-first/verification.toml`만 새로 만들며
명령을 실행하거나 기존 binding을 덮어쓰지 않는다. 바뀐 binding은 render로 lock에 반영한다.
central CLI에서도 `scripts/ai-first verify --repo <consumer-root>` 뒤에 같은 옵션을 쓴다.

discovery는 `scripts/check.sh`와 package script `check`/`test`를 먼저 제안한다. native
entrypoint가 없으면 Cargo workspace test, Go package test, Python unittest discovery를
해당 project 파일에서 찾아 제안한다. Python test 파일이 있다고 unittest와 호환됨을
보장하지는 않으므로 출력의 실제 test count와 native toolchain을 확인한다.
후보가 없는 custom project는 기존 runner 하나를 다음 형식으로 연결한다.

```toml
schema_version = 1

[[checks]]
id = "native-check"
argv = ["bash", "scripts/check.sh", "--fast"]
coverage = ["Native fast gate; browser and release checks excluded"]
timeout_seconds = 300
```

`argv`는 shell 문자열이 아닌 argument 배열이며 저장소 루트에서 실행한다. native manifest의
명령들을 복사하지 말고 manifest runner와 그 모드를 연결한다. `skip_exit_codes`는 runner가
정의한 nonzero skip code가 있을 때만 지정한다. coverage는 실제 연결 모드와 일치해야 한다.
공통 version/source/profile/heading assertion은 standalone checker가 선언과 lock을 기준으로
검사한다. 기존 native script에 복제된 공통 assertion은 최초 migration에서 한 번 제거하고
`python3 .ai-first/check.py` 호출로 연결한다. 제품 고유 required-file/invariant, publication과
외부 source 검증은 유지한다. 이후 framework version/profile 갱신에는 선언과 generated
artifact를 갱신하며 native assertion을 반복 수정하지 않는다. render가 native script를 자동
편집하지는 않는다.

## 실행과 결과 재사용

```sh
python3 .ai-first/verify.py --run
python3 .ai-first/verify.py --run --select native-check
python3 .ai-first/verify.py --run --output <private-report>
python3 .ai-first/verify.py --report <private-report>
```

기본 JSON은 stdout, native 출력은 stderr로 분리한다. `--output`은 repository 밖의
존재하지 않는 파일에만 저장한다. stdout을 tracked 파일로 redirect하지 않는다.
검증 로그와 command metadata에는 private 정보가 있을 수 있으므로 공개 기록에는 필요한
판정만 정제한다. 저장할 파일의 부모 디렉터리는 미리 준비한다.

| Check 상태 | 의미 |
| --- | --- |
| passed | 명령이 0을 반환 |
| failed | skip code가 아닌 실패 exit |
| skipped | binding에 명시한 skip exit |
| unavailable | 실행 파일 부재 또는 실행 불가 |
| timeout | 제한 시간을 넘겨 프로세스 종료 |
| interrupted | 실행 중 interrupt를 받아 종료 |
| not_run | 선택하지 않았거나 interrupt 이후 실행하지 않음 |

모든 check가 passed일 때 aggregate도 passed다. 나머지는 incomplete다. 검증 전후의
source identity가 다르면 stale이 우선한다. `--run`과 `--report`는 passed에만 exit 0,
incomplete/stale에는 exit 1, binding·입력 오류에는 exit 2를 반환한다. `--plan`의 unbound는
실행 성공이 아니라 후보 탐색 성공이다.

report에는 check별 coverage·exit·소요 시간, 검증 전후 revision/content digest와 OS/Python
version을 남긴다. `--report`는 현재 binding, source와 대조한다. 이는 서명된 증명이나
환경 재현 보증이 아니다. jj/Git에서는 현재 source 목록을 사용하고, VCS가 없는 저장소는
build/dependency 디렉터리를 제외한 filesystem fingerprint를 사용한다. 파일 mode는 Git과 같이
executable bit만 비교하므로 clone의 일반 권한 정규화가 내용 drift로 오인되지 않는다.
ignored 파일, submodule 내부, 실제 toolchain/dependency version, remote/live 상태는
이 fingerprint의 범위 밖이다. symlink target의 외부 내용도 읽지 않는다.
revision도 비교하므로 jj describe/new처럼 내용이 같아도 revision이 바뀌면 stale이다.
원래 report의 content digest와 diff를 검토해 증거의 재사용 가능성을 판단할 수 있지만
이를 새 revision에서 실제 실행한 결과나 same-SHA CI라고 표시하지 않는다.

native runner가 내부 check를 생략하고도 exit 0을 반환하면 공통 runtime은 이를 알 수 없다.
예를 들어 quick mode의 passed를 full gate 통과로 보고하지 않는다. 스킬은 native 출력의
count/skip와 원래 요청의 대상·방향·실행 경로를 함께 확인한다. source revision이 같아도
새 탭 성공이 기존 탭 복구를 입증하지 않으며, 의미·시각적 acceptance는 제품 소유자가 판단한다.

## 갱신과 제거

runtime과 스킬은 framework version 및 lock digest로 함께 갱신된다. 기존 repository의
같은 경로에 framework가 소유하지 않는 다른 스킬이 있으면 render가 중단되어 보존한다.
profile을 제거하고 render하면 이전 lock이 소유한 변경되지 않은 generated 파일만 제거한다.
수동 수정이 있으면 먼저 보존 또는 복원할 때까지 중단한다. binding은 repository 소유이므로
남겨 둔다. 기존 profile 미선택 소비 저장소의 schema와 output은 그대로 유지된다.

## 검증 기준

runtime 회귀 검증은 실패/skip/도구 부재/timeout, subset, stale source, report 재사용,
binding 오류, private output 경계와 profile 도입·제거를 다룬다. standalone fixture는
central checkout 없이 runtime 실행과 generated skill drift 검출을 확인한다.
실제 consumer와 held-out 평가의 결과 및 한계는 `docs/completed-milestones.md`가 소유한다.

repository skill의 위치와 discovery 규칙은 [공식 Codex skills 문서](https://developers.openai.com/codex/skills)를
확인했다. 일반 prompt 규칙을 더 쌓기보다 outcome과 기존 권한을 보존하는 설계는
[공식 최신 model guide](https://developers.openai.com/api/docs/guides/latest-model)를 따른다.
