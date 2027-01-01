# Security Checklist Evaluator

화면 없는 소프트웨어·시스템을 포함한 범용 보안성 점검 체크리스트와 평가 에이전트입니다.

- `checklist/` — 체크리스트 문서본, CSV 및 생성 워크북. `security-checklist-automatable-763.csv`의 763은 판본 식별자다.
- [정보보호 공시 증적 대조](reports/information-security-disclosure-crosswalk.md) — SEC-249의 적용 대상, 예외, 시점 및 원천 증적
- `evaluator/` — 평가 에이전트 지침과 스크립트
  - `SKILL.md` 평가 지침
  - `prepare_evaluation.py` 평가 패킷 생성
  - `apply_results.py` 결과 반영
  - `case_modules.json` 케이스별 적용 모듈

외부 기준(ISO, ISMS-P, CSAP, NIST, KISA CCE, RFC, CWE, SOC 1·2·3, ITGC, AI기본법 고영향 인공지능) 근거를 항목별로 명시합니다.
