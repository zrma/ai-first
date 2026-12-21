# Local VCS task workflow

`1.10.1`의 선택형 `vcs-closeout`은 agent의 change 작업을 시작 기록, 사본 소유,
선형 통합, 종료 확인으로 연결한다. `vcs-jj`와 Python 3.11+, Git, jj가 필요하다.
선언/lock schema 1과 기존 `--revision`/`--closeout` 명령은 유지한다.
도구는 읽기, working-copy snapshot과 private 상태 기록만 수행하며 자동 삭제·push를 하지 않는다.

## Start and resume

첫 수정과 임시 사본 생성 전에 canonical workspace root에서 실행한다.

```sh
export AI_FIRST_VCS_SESSION="<private-state-directory>/task.json"
python3 .ai-first/vcs.py start
# 중단했던 같은 작업은 덮어쓰지 않고 이어간다.
python3 .ai-first/vcs.py resume
```

상태 파일은 모든 저장소 checkout 밖의 새 파일이어야 하며 permission 0600으로 생성된다.
기존 working copy, workspace/root, 참조 없는 head, Git worktree, bookmark와 tag를
기록한다. 같은 파일로 start를 반복하면 실패한다. 환경 변수 대신 `--state`도 지원한다.
read-only answer/review에는 세션을 만들지 않는다. 기존 native start-work/readiness는
시작 기록 뒤에 실행하며 native helper에도 같은 환경 변수를 전달한다.

## Own a task copy

새 사본을 만들기 전에 canonical root에서 등록한다.

```sh
python3 .ai-first/vcs.py own --path "<new-task-copy>"
# 이후 승인된 native jj workspace 또는 Git-backed 격리 사본을 생성한다.
```

이미 존재하는 경로, 기본/기존 workspace 안팎을 덮는 경로는 거부한다. 등록은 삭제
권한이 아니며 생성 실패·중단 시에도 같은 기록을 보존한다. 관련 작업이 이미 진행
중이거나 기본 WC가 dirty이면 별도 사본에서 작업하고 원래 WIP를 그대로 둔다.
소유하지 않은 기존 작업을 정리 대상으로 바꾸지 않는다.

여러 사본을 한꺼번에 만들 때는 존재하지 않는 작업 전용 상위 디렉터리 하나를
`own`으로 등록하고 그 아래 사본과 빌드 캐시를 둔다. 중복·중첩 등록은 거부한다.
공유 폴더와 세션 기록, 보존할 증거는 이 경로 밖에 둔다. 종료할 때 하위 사본이
사라져도 등록한 상위 경로에 캐시나 빈 폴더가 남으면 실패한다. 독립 clone 안의
고유 이력은 회수 전에 그 사본에서 확인한다. 미등록 외부 경로는 자동 발견하지 않는다.

## Validate linear integration

native gate와 attribution description 뒤, bookmark를 이동하기 직전에 실행한다.

```sh
python3 .ai-first/vcs.py integrate --revision <candidate>
# 승인된 publication에만:
jj git fetch --remote origin
python3 .ai-first/vcs.py integrate --revision <candidate> --remote origin
```

후보가 현재 main과 시작 main을 선형으로 이어야 하며 conflict와 새 merge를 거부한다.
remote 옵션은 실제 remote head를 조회하고 fetched ID 및 후보 조상을 대조한다.
stale이면 bookmark/push 전에 멈추고 미출고 변경만 최신 remote 위에 선형 재적용한 뒤
native 검증을 다시 한다. 기존 published history와 release ref는 재작성하지 않는다.
검사 자체가 publication을 승인하거나 bookmark를 이동하지 않는다. native finalize는
이 검사를 bookmark 이동 전에 연결한다. shared jj workspace에서는 `@`도 지원하고,
별도 clone은 결과를 canonical repository에 가져온 뒤 full commit ID로 검사한다.

기본 bookmark는 `main`이며 `[vcs].bookmark`로 설정한다. 과거 merge를 보존하는
`[vcs].linear_history_base`는 도입 당시 full lowercase commit ID로 고정한다. 검사
통과를 위해 앞으로 옮기지 않는다. `--base`는 기존 일회 검사에서 지원한다.

## Finish and reclaim

검증한 결과를 승인된 기본 북마크에 선형 반영하고 새 빈 작업 사본을 만든다. 출고 시
원격 SHA를 대조한다. 출고 권한이 없으면 기본 북마크를 이동하지 않는다. 보존 예외가
없으면 후보와 세션을 유지하고 승인 대기로 보고한다. 종료를 위해 임의로 push하지 않는다.
소유 사본의 고유 결과가 durable history에 포함됐는지 확인한 뒤 해당 사본만 등록을
해제하고 회수 가능한 방식으로 경로를 정리한다. jj forget이 Git 등록도 없앨 수 있으므로
각 inventory를 다시 읽는다. canonical root에서 마지막으로 실행한다.

```sh
python3 .ai-first/vcs.py finish
```

완료 후보, empty WC/expected parent, 새 orphan head, 미분류 workspace/Git 등록과
소유 경로의 directory/symlink 잔여물을 검사한다. 공유 Git hook의 직접 경로 참조와 hooksPath도 확인한다. package prepare가 공통 hook을
임시 사본의 실행 파일에 연결했다면 canonical workspace에서 native hook 설치 절차로
복구한다. 사용자 정의 hook을 무조건 덮어쓰지 않으며 검사기는 hook을 실행하지 않는다.
기존 dirty WC는 정확한 시작 ID를 유지한다. 완료 후보가 기본 브랜치에 포함되고
새 빈 WC가 그 후보 위에 있을 때만 예외를 인정한다. 시작 WC가 비어 있었다면 부모
전체가 후보 이력에 있어야 한다. 변경이 있었다면 같은 change ID와 부모, 동일한
전체 파일 트리가 후보 이력에 있어야 한다. 이때도 기존 북마크는 종료까지 보존한다.

기존 secondary workspace는 시작 위치와 ID를, 기존 bookmark와 release tag는 원래
대상을 유지해야 한다. 동시 작업으로 바뀌면 삭제/복원하지 않고 보존·분류 후 재개한다.
성공한 기록은 재사용하지 않는다. 실패·중단은 완료가 아니며 기록과 이유·재개점을 남긴다.

## 승인된 로컬 북마크 정리

사용자가 기존 로컬 북마크와 중복 이력 정리를 명시적으로 승인한 경우에만 사용한다.
기본 북마크에 반영된 커밋의 전체 ID와 시작 기록의 정확한 이름을 지정한다.
삭제 전에 변경 의도와 고유 이력, 이후 되돌린 변경 여부도 별도로 검토한다.

```sh
python3 .ai-first/vcs.py audit --retire-bookmark <exact-name> <replacement-sha>
# 승인된 정리와 작업 사본 전환 후 후보를 검증한다.
python3 .ai-first/vcs.py integrate --revision <candidate>
python3 .ai-first/vcs.py finish --retire-bookmark <exact-name> <replacement-sha>
```

진단은 후보가 없으면 시작 시 기본 이력으로 대조한다. 진단은 삭제도 승인 기록 저장도
하지 않는다. 정리 후 마감이 실패했다면 원래 세션을 재사용한다. 여러 이름은 옵션을
반복한다. 마감 시 지정한 이름은 사라져 있어야 하고 기본 북마크는 지정할 수 없다.
원래 커밋 자체가 후보 이력에 있거나, 원래 부모가 후보 이력에 있고 단일 부모 커밋의
비어 있지 않은 패치가 일치해야 한다. 파일 객체 ID 외에 경로, 모드, 문맥과 공백을
비교하므로 일부만 반영했거나 문맥이 달라진 변경은 자동 인정하지 않는다.
원본 객체가 사라져 대조할 수 없어도 중단한다.

기존 빈 작업 사본의 부모 중 검증한 대상만 통합된 것으로 처리한다. 미저장 변경,
다른 북마크와 태그, 작업 공간 및 잔여물 검사는 유지한다. 성공하면 원래 시작 기록과
함께 `retired_bookmarks`에 이름별 대체 커밋을 남긴다. 이 옵션은 원격 변경 권한을 부여하지 않는다.

## 잔여물 진단과 재개

평소에는 `finish`가 잔여물 검사까지 수행한다. 재적용이나 중단 뒤에는 같은 세션에서
`python3 .ai-first/vcs.py audit`로 진단한다. 출력은 경로와 변경 ID를 포함하는
비공개 JSON이다. `pending`에 항목이 있거나 진단이 실패하면 종료 코드는 1이다.
새 head(빈 변경 포함), 새 북마크, jj와 Git 등록, 남은 경로를 분리한다. 기존 head와
보조 작업 공간은 따로 표시한다. 진단은 snapshot을 만들지 않고 세션도 갱신하지 않는다.
작업 사본 상태, hook, 이력 보존과 후보 검증은 여전히 `finish`에서 확인한다.

- 최신 기준에 재적용하기 전 이전 후보 ID를 기록한다. 반영 여부는 전체 변경 범위와
  파일 내용으로 대조한다. 새 미참조 head에 고유 작업이 있으면 보존하고, 폐기는
  복구 가능성과 승인 범위를 확인한 뒤 수행한다. 동시 작업은 원 소유자와 분류한다.
- 새 보조 북마크는 미출고 후보를 직접 가리켜도 기본 불허다. 예외가 필요한 저장소만
  `.ai-first.toml`의 `[vcs]`에 `allow_extra_bookmarks = true`를 지정한다. 기본값은
  `false`다. 시작과 종료 시 모두 허용해야 하며 이전 세션의 누락 값도 불허로 본다.
  허용한 저장소에서도 보존할 이름마다 `--keep-bookmark <exact-name>`을 지정한다. 여러 개면 옵션을 반복한다. 진단에 준 값은 저장되지 않으므로 종료에도
  명시한다. 이름 패턴으로 일괄 예외 처리하지 않는다. 삭제나 원격 이동 권한은 별도다.
- 시작 기록의 직접 편집은 금지한다. 새 기록의 체크섬은 실수로 인한 변경을 탐지한다.
  인증 기능은 없다. 이전 버전의 기록은 경고 후 기존 기준을 유지하며 다음 저장 때
  체크섬을 추가한다. 손상되면 원본을 복원하고 기존 세션으로 재개한다.

## 이전 작업의 미종료 기록과 잔여 사본 확인

작업 인계나 일괄 정리 전에는 기본 작업 공간에서 다음 검사를 실행한다.

```sh
python3 .ai-first/vcs.py scan-residue
python3 .ai-first/vcs.py scan-residue <previous-session> <another-session>
```

첫 명령은 현재 루트 외의 jj 작업 공간과 Git worktree 등록을 시작 시점과 관계없이
표시한다. 두 번째는 같은 저장소의 신뢰하는 외부 세션 파일을 함께 점검한다.
세션 위치는 임의이므로 명시한 파일만 검사한다. 기록을 생략하면 미등록 사본과
과거 세션의 종료 여부는 알 수 없다. 같은 경로가 두 목록에 있어도 사본은 하나다.

비공개 JSON에서 보조 등록, 미종료 기록, 남은 소유 경로나 검사 오류가 있으면
`review_required`가 참이고 종료 코드는 1이다. 모두 없으면 0이다. 정책이 바뀐
기록의 상태도 표시하지만 재개 검사를 완화하지 않는다. 현재 작업도 표시될 수 있다.
실제 사용 여부, 고유 변경과 복구 가능성을 별도로 확인한다. 이 검사는 스냅샷을
만들거나 삭제하지 않으며 기존 `finish`나 `audit-batch`의 성공 조건을 바꾸지 않는다.

## 여러 저장소의 마지막 점검

모든 빌드와 정리가 끝나면 계획한 저장소마다 신뢰하는 종료 기록 하나를 명시한다.
파일 존재 여부로 목록을 만들면 누락된 세션을 발견할 수 없다.

```sh
python3 .ai-first/vcs.py audit-batch <first-session> <second-session>
```

각 항목을 독립적으로 읽고 세션 누락·중복·미완료, 잔여물 재발과 hook 참조를 확인한다.
한 곳이라도 실패하면 비공개 JSON 목록을 출력하고 1로 끝난다. 종료한 세션을 다시
열거나 고치지 않는다. 후속 작업으로 달라진 항목은 현재 소유자를 확인한다. 이 검사는
명시하지 않은 저장소, 사용자 파일 내용이나 원격 CI의 상태를 보증하지 않는다.

## Native and CI boundaries

일반 `.ai-first/check.py`는 input/output/interface 무결성을 검사한다. 로컬 이력과
마감 검사를 일반 CI에 자동 삽입하지 않으므로 CI 전용 후보 변수나 full-history checkout은
요구하지 않는다. 기존 제품 CI와 native gate는 유지한다. native helper는 세션 변수가
있으면 resume/integrate를 호출하고 generated agent 지침은 change 작업에서 그 변수를
설정하도록 요구한다. helper가 없는 저장소는 같은 공통 명령을 직접 실행한다.

이는 agent 지침과 명시적 실행 검사이며 임의 명령을 강제 차단하는 hook/sandbox나
server-side branch rule은 아니다. 생성 시 등록하지 않은 외부 clone의 전수 발견,
고유 결과의 의미상 중복 판정, GitHub release asset 변조 검증은 지원하지 않는다.
기존 `--closeout`의 keep 인자는 일회 감사 호환용이며 시작 기록을 대체하지 않는다.

jj 0.38 이전 root metadata는 현재 root와 유일한 WC ID가 확인되는 경우만 지원한다.
위치를 모르는 secondary나 모호한 identity는 실패하며 임의 경로를 추정하지 않는다.
