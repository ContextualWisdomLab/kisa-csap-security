---
name: ai-compliance-report
description: Use when writing Korean high-impact AI operator accountability documents and security audit checklist reports.
version: 0.1.0
author: Seongho Bae (seonghobae), Hermes Agent
license: LicenseRef-Proprietary
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [ai-compliance, security-checklist, korean, docx]
---

# 고영향 인공지능 사업자 책무 및 보안 심사 서류

한국어로 고영향 인공지능 사업자 책무 서류와 보안 심사 체크리스트 매핑 문서를 작성한다. 법적 근거는 [AI 책무 근거와 경계 행렬](references/ai-compliance-guide.md)에 고정한다. 일반 업무 보고서 (서식·렌더 파이프라인은 스킬 내 scripts/와 OFL Noto 글꼴로 자립 제공된다).

## When to Use

- 고영향 인공지능 사업자 책무 관리 체계 보고서(5대 책무, 게시 사항, 이용사업자 적용 판단)를 작성할 때.
- 보안 심사 체크리스트(예: KISA CSAP 계열)를 AI 책무 항목과 매핑한 경계·구축 보고를 작성할 때.
- 일반 경과·공정률 보고서나 학술 원고에는 적용하지 않는다. 일반 보고서는 조직의 일반 보고서 스킬을 쓴다.

## Prerequisites

- Python 3.10 이상과 `python-docx==1.2.0`, `fonttools==4.60.1`, `regex==2025.11.3`. PDF 검사는 Poppler `pdffonts`.
- 본 스킬 디렉터리의 `scripts/`, `assets/`(OFL Noto 글꼴), `references/`.
- 한국어 교정 스킬이 있으면 본문에 적용한다. 법령 인용은 [AI 책무 근거와 경계 행렬](references/ai-compliance-guide.md)에 있는 조문 번호와 정확한 문구를 그대로 쓴다. 근거를 만들어내지 않는다.

## How to Run

이 스킬 디렉터리 기준 절대 경로로 실행한다.

```text
python scripts/build_report.py --input examples/sample-ai-report.json --output output/report.docx
python scripts/render_pdf.py --input output/report.docx --output-dir output/pdf --renderer auto
python scripts/check_line_breaks.py --pdf output/pdf/report.pdf
```

입력 계약은 [입력 형식](references/input-format.md)과 같다. 서식 명세는 [서식 명세](references/layout-spec.md), 글꼴·렌더 정책은 [글꼴 정책](references/fonts.md)을 따른다. 기존 출력 파일은 덮어쓰지 않는다.

## Procedure

1. **문서 계약을 정한다.** 독자, 목적, 기준 법령 버전(고시·시행령 시행일), 조사 기준시각, 전달 형식을 확인한다. 사업자 유형(개발사업자/이용사업자/복수 역할)을 먼저 확정한다. 이 판단이 이 문서의 모든 경계를 바꾼다.
2. **법적 근거를 조문 단위로 인용한다.** [AI 책무 근거와 경계 행렬](references/ai-compliance-guide.md)의 조문 번호(법 제34조, 시행령 제27조 제1항~제5항, 고시 제4조~제8조)를 그대로 쓴다. 조항의 호 번호와 판단 요건(중대한 기능 변경, 이행 간주 범위)을 원문 그대로 옮긴다. 요약을 조문보다 먼저 쓰지 않는다.
3. **5대 책무 현황표를 쓴다.** 위험관리방안(고시 제4조), 설명 방안(제5조), 이용자 보호 방안(제6조), 사람의 관리·감독(제7조), 안전신뢰문서 작성·보관(제8조) 각각에 대해 이행 내용, 근거 문서 위치, 게시 여부, 담당자, 보관 경로·보관 종료일을 표로 만든다. 미이행·미확인은 사실대로 쓴다. 완료를 추정하지 않는다.
4. **게시 사항(시행령 제27조 제1항)을 점검한다.** 위험관리정책 및 조직체계, 설명 방안 주요 내용, 이용자 보호 방안, 관리·감독하는 사람의 성명 및 연락처 네 항목의 게시 위치와 게시 기간을 행마다 확인 기록으로 남긴다.
5. **이용사업자 적용 판단을 쓴다.** 시행령 제27조 제3항(이행 간주) 적용 여부, 공급자가 이행한 조치 범위, 중대한 기능 변경 유무를 기록한다. 간주 대상(위험관리·설명·이용자 보호)과 간주 제외(사람의 관리·감독, 문서 작성·보관)를 [경계 행렬](references/ai-compliance-guide.md#경계-행렬)로 표시한다. 간주 제외 항목에 공급자 문서를 근거로 쓰지 않는다.
6. **보안 심사 체크리스트 매핑을 쓴다.** 사용 중인 체크리스트 항목 ID마다 매핑 책무(고시 조항), 이행 간주 여부, 직접 이행 여부, 증적 위치를 표로 남긴다. [경계 행렬](references/ai-compliance-guide.md#경계-행렬)의 ID 목록을 기준으로 쓰되, 대상 저장소 카탈로그에서 실측해 최신 상태를 확인한 뒤 쓴다.
7. **미확인·후속 조치를 분리한다.** 확인한 사실, 추정, 소유자 결정 대기를 구분해 절을 나눈다. 측정 시각과 시간대(KST/UTC)를 붙인다. 과거 측정값을 현재 상태로 쓰지 않는다.
8. **새 DOCX를 생성한다.** 위 명령으로 만들고, 필요한 표·캡션·번호 목록은 [입력 형식](references/input-format.md) 계약 안에서 넣는다. 표마다 `표 N. 제목` 캡션을 붙인다. 명령어·설정 파일은 본문 문단으로 풀지 않고 표 안에 넣는다.
9. **첫 독자 검토와 렌더 검사를 한다.** [독자 중심 보고서와 렌더 검증](references/reader-first-render-verification.md)과 [실적 보고의 조사와 대조](references/achievement-evidence.md)를 따른다. PDF 요청 시 모든 쪽을 이미지로 검사하고, 쪽마다 통과·차단·미검사를 판정해 기록한다. 차단이 남으면 전달하지 않는다.

## Pitfalls

- 조문 요약이 원문의 요건(호 번호, 판단 기준)을 바꾸면 문서 전체가 틀린 근거가 된다. 인용 조항은 원문 그대로 옮긴다.
- 이행 간주(시행령 제27조 제3항)는 공급자가 실제로 이행한 범위까지만 적용된다. 공급자 이행 범위 확인 없이 간주를 주장하지 않는다.
- 사람의 관리·감독과 안전신뢰문서 보관(고시 제7조·제8조)은 시행령 제27조 제3항의 인정 대상에 들어 있지 않다. 공급자 문서를 이 항목의 근거로 쓰지 않는다.
- 게시 사항(시행령 제27조 제1항)에서 "관리·감독하는 사람의 성명 및 연락처"를 빠뜨리지 않는다. 성명·연락처를 모르면 미확인으로 명시한다.
- 보안 심사 체크리스트 ID·항목 수를 이전 보고서 값으로 재사용하지 않는다. 대상 저장소 카탈로그에서 실측해 최신 값을 확인한 뒤 쓴다.
- 법령 개정(별표 1, 공청회 방안 등)이 진행 중이면 그 시점을 명시하고, 미확정 내용을 확정된 의무로 쓰지 않는다.

## Verification

- 제목·조직·보고일·작성자, 모든 절·표·수치·조문 번호가 실제 DOCX에서 일치하는지 읽어 확인한다.
- 5대 책무 표의 행마다 근거 조항과 문서 위치가 대응하는지, 미이행·미확인이 사실대로 표시됐는지 확인한다.
- 게시 사항 4개 항목의 게시 위치·게시 기간이 실측 기록과 일치하는지 확인한다.
- 이용사업자 적용 판단에서 간주 대상/제외 구분이 [경계 행렬](references/ai-compliance-guide.md#경계-행렬)과 일치하는지 확인한다.
- 체크리스트 매핑 표의 항목 ID·항목 수가 대상 저장소 카탈로그 실측값과 일치하는지 확인한다.
- 렌더 PDF의 모든 쪽을 이미지로 검사하고 쪽별 판정 기록을 남긴다. 한 쪽이라도 차단·미검사면 전달하지 않는다.
- 원본/최종 파일 해시와 렌더 근거는 별도 비공개 기록에 남긴다.
