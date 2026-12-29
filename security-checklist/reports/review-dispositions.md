# PR #7 review-thread dispositions

25 original review threads are accounted for individually. No thread was closed, dismissed, reviewed, or posted to GitHub by this worker. Test references are local offline regression tests; documentary changes are not runtime compliance claims.

| # | Thread ID / original URL | Disposition | Change | Evidence / counterexample |
|---|---|---|---|---|
| 1 | [PRRT_kwDOWDqzr87I69dV](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055569282) | 수정 | 미확인 증적·조치 모두 저장 | test_results.Results.test_unverified_preserves_both |
| 2 | [PRRT_kwDOWDqzr87I69dk](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055569301) | 수정 | = 시작 증적을 literal string으로 저장 | test_results.Results.test_text_and_date |
| 3 | [PRRT_kwDOWDqzr87I69du](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055569317) | 수정 | 동일 부모 ID 행과 자식 전부 선택 | test_prepare.Pack.test_parent_id_row_and_children |
| 4 | [PRRT_kwDOWDqzr87I69dw](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055569322) | 수정 | TIMINGS 우선; 겹치는 단계 별도 경로 보존 | test_prepare.Pack.test_timing_includes_children |
| 5 | [PRRT_kwDOWDqzr87I69d0](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055569332) | 수정 | 기한 직접 None 대입 | test_results.Results.test_clear_due |
| 6 | [PRRT_kwDOWDqzr87I69d4](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055569341) | 수정 | 시트 중복 ID 사전 거부 | test_results.Results.test_duplicate_sheet_id |
| 7 | [PRRT_kwDOWDqzr87I69d9](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055569346) | 수정 | 비문자열 ID 오류 수집 | test_results.Results.test_invalid_rows_collected |
| 8 | [PRRT_kwDOWDqzr87I7KWt](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657046) | 수정 | 11탭 생성본·생성기·consumer 헤더 제공 | test_workbook.WorkbookRoundtrip.test_full_and_subset_public_roundtrip |
| 9 | [PRRT_kwDOWDqzr87I7KWx](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657052) | 수정 | SEC-146.2 확정 clock-skew 포함 만료 경계; iat/nbf 허용과 구분 | checklist/headless-software-security-checklist.csv SEC-146.2; 공식 RFC7519 §4.1.4 |
| 10 | [PRRT_kwDOWDqzr87I7KW0](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657056) | 수정 | SEC-026.2와 SEC-148.1 확정 무효화 상한으로 정합화 | checklist/headless-software-security-checklist.csv SEC-026.2/148.1 |
| 11 | [PRRT_kwDOWDqzr87I7KW3](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657059) | 수정 | 동일 원인도 별도 ID 추적; None 직접 대입 | test_results.Results.test_clear_due |
| 12 | [PRRT_kwDOWDqzr87I7KW7](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657066) | 수정 | 동일 디렉터리 임시 저장 후 os.replace | test_results.Results.test_atomic_save |
| 13 | [PRRT_kwDOWDqzr87I7KW9](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657070) | 수정 | 설계 최초 시점이 포함하는 폐기 항목 검증 | test_prepare.Pack.test_overlap_design_includes_disposal |
| 14 | [PRRT_kwDOWDqzr87I7KXA](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657074) | 수정 | case_selection/enabled_modules/alternative_checks 패킷 저장 | test_prepare.Pack.test_case_metadata_survives_packet |
| 15 | [PRRT_kwDOWDqzr87I7KXB](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657078) | 수정 | 잔존 JSON 있으면 재사용 거부; manifest 명시 | test_prepare.Pack.test_range_excludes_stale |
| 16 | [PRRT_kwDOWDqzr87I7KXE](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657083) | 수정 | 저장소 상대 CSV 경로 | evaluator/SKILL.md CSV 경로; test_prepare.py |
| 17 | [PRRT_kwDOWDqzr87I7KXF](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657085) | 수정 | 외주를 수행 주체 축으로 지정 | test_prepare.Pack.test_case_modules_written |
| 18 | [PRRT_kwDOWDqzr87I7KXJ](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5055657089) | 수정 | 미확인 필수 항목은 철수gate FAIL | test_withdrawal_gate.Gate.test_missing_observation_is_failure_not_pass |
| 19 | [PRRT_kwDOWDqzr87JR1Us](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5065506550) | 기존 원격 수정 보존 | 0391320 변경 식별자별 대조 유지; 두 CSV 정합 | SEC-230.5 full/automation shared-field comparison |
| 20 | [PRRT_kwDOWDqzr87JR1Uw](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5065506553) | 수정 | 고영향 또는 생성형 대상으로 제한; 시행령23조4항 예외 분리 | SEC-231.1; reports/verification.md 공식 법령 |
| 21 | [PRRT_kwDOWDqzr87JR1Uz](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5065506558) | 기존 원격 수정 보존 | 변경 건별 재고지 일시·대상 확인 | SEC-231.4 full/automation shared-field comparison |
| 22 | [PRRT_kwDOWDqzr87JR1U3](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5065506563) | 수정 | 34조1항 조치 이행 근거의 5년 보관으로 범위 수정 | SEC-235.1 및 evaluator/SKILL.md; 시행령27조2항 |
| 23 | [PRRT_kwDOWDqzr87JR1U7](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5065506567) | 기존 원격 수정 보존 | 기존/유예 후 시작 사업의 완료 기준 분리 | SEC-236.1 full/automation shared-field comparison |
| 24 | [PRRT_kwDOWDqzr87JR1U9](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5065506569) | 수정 | 켜기 모듈이 해당없음 후보보다 우선; 자동 면제 금지 | test_prepare.Pack.test_case_ai_high_impact_conflict_not_auto_exempt |
| 25 | [PRRT_kwDOWDqzr87JR1VB](https://github.com/ContextualWisdomLab/kisa-csap-security/pull/7#discussion_r5065506575) | 수정 | SEC-233.1 제공사업자 현행 의무와 운용자 준비항목 분리 | SEC-233.1; evaluator/SKILL.md; 법34조1항4호 |

## Limits

Token policy and law text changes are documentary requirements. No live token or application attack test was run. Full-column comparisons and fixture regressions do not replace the responsible organization’s submitted evidence. The expiry planner falls back to full scope when dependencies/impact are unbounded.
