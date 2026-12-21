### Capability Profile: verification

- 변경 검증과 완료 보고에는 `.agents/skills/ai-first-verify/SKILL.md`를 사용한다.
- `python3 .ai-first/verify.py --plan`으로 연결된 검증과 coverage를 확인하고
  승인된 범위의 `--run`으로 실행한다. native runner의 내부 명령을 별도로 복제하지 않는다.
- 일반 변경은 통합 전 기준 커밋의 전체 SHA를 `--plan`과 `--run` 양쪽에 `--base`로
  전달한다. 릴리스와 기준 불명 시에는 생략해 전체 검사를 실행한다. `scoped_passed`는
  변경 범위 통과이며 제외된 검사를 명시한다. 무거운 로컬 검사는 저장소 간에도 하나씩 실행한다.
- 결과를 읽을 때는 `--summary`로 전체 판정과 검사별 범위를 확인한다. 자동화의 기본 출력은 JSON이다.
- binding과 discovery는 권한을 부여하지 않는다. 명령 성공과 제품 시나리오 충족을
  구분하고 skip·stale·미검증을 결과에 반영한다.
