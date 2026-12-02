# Figures — 이미지 OCR 인덱스 (PDF 도식·화면 캡처)
「클라우드서비스 보안인증기준 해설서(2026.07)」와 「클라우드 취약점 점검 가이드(2024)」의 이미지 3,831장은 전수 OCR로 정리했습니다. 「침해사고 분석 절차(2010)」는 별도 후보 이미지 83장을 OCR했고, 텍스트가 검출된 75장의 의미 있는 내용을 아래 별도 섹션에 요약했습니다.

| 항목 | 값 |
|---|---|
| 이미지 추출 | `pdfimages -png` (해설서 472장 · 취약점 점검 가이드 3,359장) |
| OCR 엔진 | macOS Vision `VNRecognizeTextRequest`(원본·2600px 업스케일) + RapidOCR PP-OCRv6 (교차 검증) |
| 텍스트 검출 | 987개 고유 텍스트 블록 (크기 200×100 이상 이미지의 99~100%에서 검출) |
| 이 문서 수록 | 위 중 **한국어 UI·도식 라벨 198건** (CLI 스크린샷은 진단 방법 본문과 중복되어 제외) |

**읽는 법**: `p.N`은 PDF 페이지 번호입니다. 원본의 인쇄 페이지 번호와는 다릅니다(앞부분 표지·목차 포함).

**원문 대조**: 수록 198건 중 **128건은 같은 페이지의 PDF 텍스트 레이어 문장으로 교체**했습니다(OCR 문구 대신 원문 표기). 나머지 70건은 텍스트 레이어가 없는 이미지 전용 화면이라, 해당 59개 페이지의 이미지를 다시 추출해 **3중 판독**(① macOS Vision 원본 크기, ② Vision 2,600px 업스케일, ③ RapidOCR/PP-OCRv6)으로 교차 확인했습니다. 두 엔진이 공통으로 읽은 라벨·메뉴 경로만 남기고 잡은 조각은 버렸으며(60건 반영, 10건은 기존 판독 유지), GUI 대화상자는 캡처 화면이라 단어 일부가 여전히 뭉개질 수 있습니다. 두 엔진 판독이 가장 크게 엇갈린 **30건**은 이미지를 직접 열어 눈으로 확인해 대화상자 제목·탭·체크박스 상태·값을 손으로 고쳤습니다(예: p.72 `Security.AccountLockFailures = 5`·`Security.AccountUnlockTime = 900`, p.111 `windows.vhdx 속성 → 자세히`의 SYSTEM 권한 6종 허용, p.57 XenCenter `도움말 → View Application Log Files`, p.224 `SAM 계정과 공유의 익명 열거 허용 안 함 [사용]`, p.233 `암호 사용 기간 제한 없음(P)` 해제, p.110 `windows.vhdx 속성 → 보안` 탭 권한 6종 허용, p.114 WMI 컨트롤러 `보안` 탭 네임스페이스 트리와 `CIMV2` 선택, p.115 `Authenticated Users → 원격으로부터 사용 가능` 허용, p.187 `test` 공유 Everyone 모든 권한, p.264 macOS `방문자가 이 컴퓨터에 로그인하도록 허용` 체크, p.267 파일 공유 켬·`smb://172.30.1.43`, p.273 macOS 방화벽 **끔**, p.276 화면 보호기 `10분`). 나머지 GUI 화면은 메뉴 경로(`→`)와 수치만 신뢰하세요.

## 장별 이미지 커버리지

| 장 | 주제 | 수록 이미지 | OCR 텍스트 검출 |
|---|---|---:|---:|
| ch01 | CSAP 개요 | 9 | 0 |
| ch02 | 정보보호 정책 및 조직 | 29 | 2 |
| ch03 | 인적보안 | 42 | 0 |
| ch04 | 자산관리 | 40 | 0 |
| ch05 | 서비스 공급망 관리 | 12 | 0 |
| ch06 | 침해사고 관리 | 31 | 1 |
| ch07 | 서비스 연속성 관리 | 24 | 0 |
| ch08 | 준거성 | 14 | 0 |
| ch09 | 물리적 보안 | 48 | 0 |
| ch10 | 가상화 보안 | 36 | 0 |
| ch11 | 접근통제 | 35 | 1 |
| ch12 | 네트워크 보안 | 24 | 0 |
| ch13 | 데이터 보호 및 암호화 | 45 | 1 |
| ch14 | 시스템 개발 및 도입 보안 | 46 | 0 |
| ch15 | 국가기관등의 보안요구사항 | 37 | 3 |
| ch16 | 하이퍼바이저 CCE | 483 | 133 |
| ch17 | 서버·단말 OS CCE | 779 | 262 |
| ch18 | 관계형 DB CCE | 369 | 78 |
| ch19 | NoSQL·검색 CCE | 316 | 106 |
| ch20 | WAS·런타임 CCE | 352 | 100 |
| ch21 | 컨테이너·K8s CCE | 357 | 93 |
| ch22 | 플랫폼·빅데이터 CCE | 500 | 150 |
| ch23 | 네트워크·보안·스토리지 CCE | 200 | 53 |
| **합계** | | **3,828** | **983** |

추출된 이미지는 총 3,831장입니다. 표지·목차 등 장 경계 밖에 있는 3장은 장 매핑에서 빠져 표 합계가 3,828장이고, 여기서 검출된 고유 텍스트 블록은 983개입니다.

## 제2010-8호 — 침해사고 분석 절차 이미지

이 절은 「침해사고 분석 절차」(제2010-8호, 2010년 자료)의 이미지 OCR에서 구조가 분명한 표·도식·분석 화면을 추려 요약한 것이다. PDF의 인쇄 페이지 번호를 기준으로 적었다. 전체 451개 이미지 객체를 모두 OCR한 것이 아니라, 크기가 큰 후보 83개를 OCR했고 그중 75개에서 텍스트가 검출됐다. 아래 내용은 OCR 결과와 본문 문맥으로 확인한 당시 사례이며, 화면에 나온 제품·명령·주소·파일명·포트는 현행 IOC나 현재 운영 지침이 아니다.

### 이미지에서 읽은 분석 흐름

#### Windows 호스트 흔적 교차 확인 (p.36–66)

- 시스템 정보 화면은 OS 버전·설치 시각·가동 시간 등 호스트 기준점을 기록하는 사례다(p.36).
- 프로세스와 DLL 목록, 리스닝 포트와 포트 소유 프로세스를 맞춰 비정상 프로세스나 감춰진 리스너를 찾는 흐름이 나온다(p.38–40, 48).
- 서비스·예약 작업·자동실행 항목·레지스트리·파일 경로를 서로 대조해 위장된 지속성 흔적을 찾는다(p.44–55).
- 이벤트 로그와 파일 검색 결과를 사고 시간대, 파일 생성·수정·접근 시각으로 비교한다(p.57–60). 오래된 브라우저 캐시·취약점 스캐너 화면은 해당 환경의 당시 분석 보조 자료일 뿐이다(p.62–66).

#### 패킷 구조와 트래픽 패턴 (p.85–102)

IP 헤더 화면은 버전, 헤더 길이, 전체 길이, 식별자, 단편화 플래그·오프셋, TTL, 프로토콜, 출발지·목적지 주소, 체크섬 필드를 나눠 보여준다(p.85–86). TCP 화면은 출발지·목적지 포트, 시퀀스·확인 번호, 헤더 길이, 플래그, 윈도우, 체크섬과 옵션을 보여준다(p.87–88). 엔드포인트·대화 통계로 통신 쌍을 좁힌 뒤 패킷 목록·스트림을 대조하는 예시가 이어진다(p.93–98).

스캔 예시는 대상 포트별 SYN에 대해 열려 있는 포트는 SYN/ACK, 닫힌 포트는 RST/ACK로 응답하는 패턴을 비교한다(p.102). 이는 패킷 한두 개만으로 악성 행위나 발신자를 단정하라는 뜻이 아니다. 측정 구간, 시간, 전체 흐름과 호스트 측 증거를 함께 확인한다.

```mermaid
sequenceDiagram
    participant S as 조사 대상 외부 호스트
    participant T as 점검 대상
    S->>T: 대상 포트로 SYN 전송
    alt 포트가 연결을 수락
        T-->>S: SYN/ACK 응답
        S->>T: ACK 전송 가능
    else 포트가 닫혀 있음
        T-->>S: RST/ACK 응답
    end
```

#### DB 계정·권한 및 웹 침해 단서 (p.105–118, 129–137)

- MySQL 화면은 관리자 계정 정보와 권한 테이블 변경 전후, 원격 접속 주체별 권한 확인을 보여준다(p.105–111). 캡처에는 비밀번호 해시와 계정·주소 정보가 포함될 수 있으므로 재인용하지 않는다.
- MSSQL 예시는 DB 기능을 통한 OS 계정 조회와 서버 객체·권한 확인을 보여준다(p.116–118). 구형 명령을 실행하는 절차가 아니라, DB 감사 흔적과 OS 측 결과를 함께 보아야 한다는 사례로 읽는다.
- 웹 페이지 소스·오류 화면은 악성 스크립트/iframe 삽입과 변조된 콘텐츠, DB 데이터 내 삽입 흔적을 보여준다(p.129–131, 135–137). 삽입 문자열·주소·파일 경로는 재현 가능한 공격 지침으로 옮기지 않고, 응답 본문·저장 콘텐츠·접근 로그 간 불일치를 조사 대상으로 삼는다.

#### IRC 제어 통신과 ARP Spoofing 전파 (p.141–158)

IRC 관련 캡처는 서버 상태 화면과 패킷 스트림에서 클라이언트 접속, 채널 참여, 제어 메시지, 파일 다운로드·실행 징후를 연결한다(p.141–149). 당시 IRC 서버·클라이언트와 포트 값은 환경 한정 사례이며, 현재의 C2 판별 규칙으로 고정하지 않는다.

p.151의 도식은 취약한 단말 한 대의 감염이 같은 서브넷의 ARP 변조로 주변 단말을 악성 사이트로 유도하고, 패치되지 않은 단말에서 감염·변조가 반복되면서 네트워크 장애로 이어지는 전파 가설을 나타낸다. 도식은 당시 자료의 설명을 간결히 재구성한 것이다.

```mermaid
flowchart LR
    A[취약점이 남은 단말 감염] --> B[감염 단말의 ARP 정보 변조]
    B --> C[같은 서브넷 단말의 통신 경로 변경]
    C --> D[악성 콘텐츠로 유도]
    D --> E{대상 단말에 취약점이 남아 있는가?}
    E -->|예| F[추가 감염 및 ARP 변조]
    F --> C
    E -->|아니오| G[추가 감염은 확인되지 않음]
    B --> H[통신 장애 또는 가용성 저하]
```

별도 패킷 캡처는 동일 게이트웨이 IP에 대해 여러 MAC 주소가 응답하는 ARP 이상을 예시한다(p.155). 이는 조사 신호이지 단독 확증이 아니며, DHCP·스위치·단말 관측과 시간대별 패킷을 함께 대조한다. 후속 화면에는 악성 파일·레지스트리·실행 흔적과 보안 기능 중지 시도가 나타나지만, 해당 파일명·키·명령은 시대 한정 증거로만 취급한다(p.153–158).

### 이미지 페이지 찾아보기

| PDF 페이지 | 화면·도식 | 분석에 활용할 내용 |
|---|---|---|
| 36–40 | Windows 정보, 프로세스/DLL, `netstat` 및 포트-프로세스 대응 | 호스트 기준점과 리스너 소유 프로세스 대조 |
| 44–60 | 포렌식 수집 화면, 숨김 서비스·자동실행·이벤트 로그·파일 시각 | 서로 다른 지속성·시간 증거의 교차 확인 |
| 62–68 | 취약점 점검, 브라우저 기록, 행위 분석·DNS·메일 수집 화면 | 당시 도구별 데이터 원천과 한계 구분 |
| 85–88 | IPv4/TCP 헤더 구조와 디코드 | 패킷 필드별 해석 |
| 93–102 | 엔드포인트·TCP 대화·패킷 흐름과 스캔 응답 | 통계→세션→패킷으로 좁히는 순서 |
| 105–118 | MySQL 계정/권한과 MSSQL 객체·서버 명령 사례 | DB 감사·권한 변경과 호스트 영향을 함께 확인 |
| 129–137 | 악성 콘텐츠·iframe/스크립트 및 서버 흔적 | 페이지 응답, 저장 콘텐츠, 접근 로그 간 상관분석 |
| 141–149 | IRC 서버·클라이언트·세션 스트림·TCP 연결 | 제어 통신과 다운로드/실행 타임라인 |
| 151–158 | ARP Spoofing 전파도, 중복 ARP 응답, 파일·레지스트리 흔적 | 같은 세그먼트 영향 범위와 호스트 지속성 확인 |

---

## ch01 — CSAP 개요

- **p.1** (표지·개요) — OPEN · 공공누리 · 공공저작물 자유이용허락 · 클라우드서비스 · 보안인증기준 · Cloud Service · Security Certification Standards · Manual · Cloud st · CSAP · 과학기술정보통신부 · KISA · 한국인터넷진흥원
- **p.3** (표지·개요) — 20 / 클라우드서비스 보안인증기준 해설서 / Cloud Service Security Certification Standards Manual
- **p.4** (표지·개요) — 기준 해설서 / 클라우드서비스보안인증 (CSAP) / CSAP
- **p.18** (표지·개요) — CSAP / 클라우드서비스 보안인증기준 해설서 / Cloud Service Security Certification Standards Manual

## ch02 — 정보보호 정책 및 조직

- **p.21** (1. 정보보호 정책 및 조직) — • 정책 및 시행문서는 조직의 정보보호 목표, 위험평가 결과 등을 반영

## ch06 — 침해사고 관리

- **p.88** (5. 침해사고 관리) — 대응 전략 체계화

## ch11 — 접근통제

- **p.189** (10. 접근통제) — 1) 관리자 및 특수 권한은 최소한의 인원에게만 부여하고, 권한 부여 시 책임자 승인 절차를

## ch13 — 데이터 보호 및 암호화

- **p.219** (12. 데이터 보호 및 암호화) — 클라우드 서비스 · 회원 가입 · 서비스 이용 · 000 몰라우드 서비스 제공자 · laiS 서비스 이용 (0O 센터) · 인터넷 접속 등이 차단된 내부망에 · 서 DB 운영 · 고유식별정보, 비밀번호 등 암호화 · 회원 인증 · 서비스 제공 · 민원 처리 · 서비스 해지 · 암호화 통신 · 이용자 정보 · 접속 기독 · 각 기관별 테넌트 분리, DB or 테이를 저장 · 이용자 DB · 각 기관별 번도 백업 · 이용자 정보 파기 · 000사 · 개인정보 위탁 · 개인정보 제공

## ch15 — 국가기관등의 보안요구사항

- **p.270** (14. 국가기관등의 보안요구사항) — 보안기능 확인서 등 사전 인증이 필수적인 제품군은 국가정보원장이 안전성을 확인한 제품을
- **p.271** (14. 국가기관등의 보안요구사항) — 보안기능 확인서
- **p.284** (14. 국가기관등의 보안요구사항) — ※ 민간 클라우드컴퓨팅 서비스 보안관제 체계(국가 클라우드컴퓨팅 보안 가이드라인 [부록7])

## ch16 — 하이퍼바이저 CCE

- **p.57** (2.2 Xenserver) — XenCenter 콘솔 — 상단 메뉴 파일·보기·풀·서버·VM·저장소·템플릿·도구·창·도움말 / 빨간 박스로 “도움말 → View Application Log Files(응용 프로그램 로그 파일 보기)” 항목 강조 / 좌측 트리 Xen Master·localhost·CentOS 5.4·Windows XP SP3·DVD drives·Local storage / Event Log 탭: “Execute 'Appliance Export…' from plugin XenAppliance”(2010-08-06), “Connected to 150.23.10.33”, “Lost connection to 'Xen Master' (150.23.10.33)”
- **p.57** (2.2 Xenserver) — ^ / 이름 / 수정한 날짜 / 유형 / 크기 / G Xencenter Audt Trall / 2020-09-01 오후 2:08 / 텍스트 문서 / 4KB / 딥 Xencenter / 2020-09-01 오후 3:50 / 텍스트 문서 / 44KB
- **p.72** (2.3 ESXi) — VMware ESXi vSphere Client 창 — localhost.localdomain-관리, root@172.16.100.145 / 탭: 시스템·하드웨어·라이선싱·패키지·서비스·보안 및 사용자 / 좌측: 고급 설정·작업·저장·시작 및 종료 / 상단 버튼 옵션 편집·새로 고침·작업
- **p.72** (2.3 ESXi) — 고급 설정 표(컬럼 키·값·설명·기본값) — `Security.AccountLockFailures = 5`(사용자 계정을 잠그는 최대 로그인 시도 횟수, 기본 5), `Security.AccountUnlockTime = 900`(사용자 잠금 시간(초), 기본 900) / 하단 “계정 잠금 설정” 설명 패널에 동일 키·값·기본값 표시
- **p.73** (2.3 ESXi) — Vmware ESXi · 사용자 0m이가 수가되었습니다. 대로 · 1 가상 시스템 · 티 스토리지 · A 세트위원 · VM Network · 후가 네트워크 · 수학 수준 · 장금 모드 · 100te172161001 도용일 1 · 라이센싱 · 보면 및 사용자 · 본 사용자 추가 사용자 2장 사용자 적어 한 사로 고치 · 착용자 추가 · C 새로고침 · 사용자 이른 · Admiririgica · ESe Usr
- **p.74** (2.3 ESXi) — vClient 실행 → 탐색기 → 호스트 → 관리 → 보안 및 사용자 → 용도 파악 후 불필요한 계정이
- **p.75** (2.3 ESXi) — vClient 실행 → ESXi 호스트 → 관리 → 서비스 → TSM과 TSM-SSH 항목의 상태 확인
- **p.76** (2.3 ESXi) — vmware ESXI · T 탐색기 · 딥 포스트 · 담 가상 시스템 · 티 스토리지 · 또 네트워링 · + SL VM Netwoek · 추가 네트워크 · 100Ne172 16.100 145 : 1 도물말 1 · localhostlocaldomain 관리 · 하드웨어 · 라이센싱 · mtpd · pcscd · sicbd watchidog · simpd · TSM SSH · Visystogd · 다시 시작 · AGe Lireciory · NTP 네온 · PCISC 스마트카 · CIM 서비 · SNMP 서비 · ESXI Shall
- **p.77** (2.3 ESXi) — ￭ ESXi Shell 시간 초과 설정 확인
- **p.78** (2.3 ESXi) — Vware ESXI · localhostlocaldomain - 관리 · 하드웨어 · rool017216.100 145- 1 도움말 1 · 라미센싱 · 고급 실정 · 자동 시작 · 시간 및 날파 · 보단 및 사용자 · 옵선 편집 · C 4호 고집 1 후 작업 · Uservars ESMiShelTime Out · 모텔 및 원격 앱 연서스를 자 · a Uservan ESxShei x · THuE · 불씬 편집 - Uservars.ES30ShelTimeOut · 변경하기 전 대기 시래죠. 0오로
- **p.79** (2.3 ESXi) — mware EsXi · localhost iocaldomain 관리 · 주드웨어 · 고급 불청 · 사들 세식 · 시간 및 날씨 · rochge172.16 100.145 . 1 도움말 1 Q. 검색 · 보안 및 사용자 · 옵션 편집 · C 새로고침 · 대화형 물이 자돌의로 보그마 · Uservars ESo Shelinterachee fie · 빠른 멀더 · LO Uservan Esoushall K · 기존한 재정.. 너 · Fabe · ESxiShellInteractiveTimeOut · LeNhit eskerelMeacseeT in
- **p.80** (2.3 ESXi) — ￭ ESXi Shell 시간 초과 설정 (ESXi 6.x 기준)
- **p.81** (2.3 ESXi) — 가상 시스템 운영체제에서 MAC 주소가 변경 가능할 경우, 인증된 네트워크 어댑터를 가장하여 네트워크
- **p.82** (2.3 ESXi) — vClient 실행 → 호스트 → 네트워킹 → vSwitch0 → 보안 정책 → MAC 변경 허용 값
- **p.83** (2.3 ESXi) — vClient 실행 → 호스트 → 네트워킹 → vSwitch0 → 보안 정책 → ”비규칙 모드 허용“ 값 확인
- **p.85** (2.3 ESXi) — ￭ 가상스위치 Forged Transmits 모드 정책 확인 (ESXi 6.x 기준)
- **p.86** (2.3 ESXi) — ￭ 가상스위치 Forged Transmits 모드 정책 변경 (ESXi 6.x 기준)
- **p.88** (2.3 ESXi) — vClient 실행 → 호스트 → 관리 → 서비스 → SNMP 검색 (ESXi 6.x 기준)
- **p.89** (2.3 ESXi) — vClient 실행 → 호스트 → 관리 → 서비스 → SNMP 중지 (ESXi 6.x 기준)
- **p.91** (2.3 ESXi) — vClient 실행 → 호스트 → 네트워킹 → 방화벽 규칙 → 서비스별 IP 제한 설정 확인
- **p.92** (2.3 ESXi) — vmware ESXT · 001G17216.100145 w 도움말 1 · 가상 시스템 · 표 스토리지 · 호 네드워김 · locelhost.localdomain 네드워링 · 커도 그룹 · SNMP 서비 · SSH 서버 · SSH 플 · 8y8100 · vCaTer · vic-engne · 가상 스위지 · 물리적 NIC · snmp · ssNSaner · 방파벽 설정 · 허용된 IP 주소 · 모든 IP 주소의 모든 연결 · 다음 네트워크의 연결만 버용 · 172.16.100.145 · Vhkenel NC · TCPIP 스 · shmp
- **p.96** (2.3 ESXi) — vClient 실행 → 호스트 → 관리 → 서비스 → ntpd 활성화 여부 확인
- **p.97** (2.3 ESXi) — vmware EsXi · 서비스 NTP 네몬에가 시작되었습니다. 재정 · 면 가상 시스템 · 트 스토리지 · 요 네드워킹 · 하드웨어 · OCUI · Ibtd · hersmid · rtpd · pC3cd · stcbd-watchdog · snmpd · roct 172.16.100.145 x 1 도용달 * 1 · 라이센싱 · 그 다시 시작 · 직접 큰을 비 · 모드 기반 남구 · Actve Drectary · NTP 레몬 · PCSC 스마트 카 · GIM 서비 · SNUP 서비 · C 새도 고심 · 뉴 실행 중 · 보안 및 사용자
- **p.99** (2.3 ESXi) — vmware ESXi · 법 탐색기 · 1000E17216.100.151 38mx ) · 8 가장 시스템 · 테 스토리지 · 요 네트워킹 · tcamosticcatoman관리 · 하드웨어 · 수학 수준 · 장금 모드 · 하이션상 · / 설정 편집 · C 사로 그림 · 보안 및 사용자 · 1 최근 작업
- **p.100** (2.3 ESXi) — vClient 실행 → 호스트 → 관리 → 보안 및 사용자 → 수락 수준 설정 → Edit에서 변경
- **p.108** (2.4 Hyper-V) — 1. Hyper-v 관리자 → 해당 가상 OS 작업 → Hyper-v 설정 → 가상 컴퓨터
- **p.109** (2.4 Hyper-V) — 1. Hyper-v 관리자 → 해당 가상 OS 작업 → Hyper-v 설정 → 가상 하드 디스크
- **p.110** (2.4 Hyper-V) — `windows.vhdx` 파일 우클릭 상황 메뉴 — 탑재(M)·Windows Defender로 검사…·연결 프로그램(H)…·공유 대상(H)·이전 버전 복원(V)·보내기(N)·잘라내기(T)·복사(C)·바로 가기 만들기(S)·삭제(D)·이름 바꾸기(M)·**속성(R)**(빨간 박스) / 목록 열: 이름·수정한 날짜(2023-11-21 오전)·유형(하드 디스크 이미지 파일)·크기(4,096KB)
- **p.110** (2.4 Hyper-V) — “windows.vhdx 속성” 대화상자 [일반][보안][자세히][이전 버전] 중 **보안** 탭 — 개체 이름 `C:\Users\Public\Documents\Hyper-V\Virtual Har…` / 그룹 또는 사용자 이름: SYSTEM, Administrators(WIN-JO4FNA86S9J\Administrators), Hyper-V Administrators(WIN-JO4FNA86S9J\Hyper-V Admini…), A9159F95-7187-481B-9FE6-9BC8CB0E1A4A / SYSTEM의 사용 권한: 모든 권한·수정·읽기 및 실행·읽기·쓰기·특정 권한이 모두 **허용** 열에 체크 / [편집(E)…]·[고급(V)] 버튼
- **p.111** (2.4 Hyper-V) — “windows.vhdx 속성” 대화상자, [일반][보안][자세히][이전 버전] 탭 중 **자세히** — 개체 이름 `C:\Users\Public\Documents\Hyper-V\Virtual Hard…` / 그룹 또는 사용자 이름: SYSTEM, Administrators(WIN-JO4FNA86S9J\Administrators), Hyper-V Administrators(WIN-JO4FNA86S9J\Hyper-V Administrators) / SYSTEM의 사용 권한: 모든 권한·수정·읽기 및 실행·읽기·쓰기·특정 권한 모두 허용(✓) / [편집(E)…]·[고급(V)] 버튼
- **p.113** (2.4 Hyper-V) — net user → 계정 목록 확인
- **p.114** (2.4 Hyper-V) — “WMI 컨트롤러 속성” 대화상자 [일반][백업/복원][보안][고급] 중 **보안** — 안내문 “네임스페이스 탐색으로 네임스페이스에 관련된 보안을 설정할 수 있습니다.” / 네임스페이스 트리: Root 아래 AccessLogging·App·**CIMV2**(빨간 박스)·DEFAULT·directory·Hardware·HyperVCluster·Interop·InventoryLogging·Microsoft·msdtc·PEH·Policy·RSOP / [보안(S)] 버튼(빨간 박스)
- **p.114** (2.4 Hyper-V) — 컴퓨터 관리 콘솔 — 콘솔 트리: 시스템 도구(작업 스케줄러·이벤트 뷰어·공유 폴더·로컬 사용자 및 그룹·성능·장치 관리자), 저장소(Windows Server 백업·디스크 관리), **서비스 및 응용 프로그램**(빨간 박스) 아래 IIS(인터넷 정보 서비스) 관리자·**WMI 컨트롤**(빨간 박스) / WMI 컨트롤 우클릭 메뉴: 보기(V)·속성(R)·도움말(H) / 오른쪽 창 “WMI(Windows Management Instrumentation) — WMI 서비스를 구성하고 제어합니다.”
- **p.115** (2.4 Hyper-V) — “WMI 컨트롤러 속성” 위에 뜬 “보안 대상: ROOT\CIMV2” 대화상자 — 그룹 또는 사용자 이름: Authenticated Users, LOCAL SERVICE, NETWORK SERVICE, Administrators(WIN-JO4FNA86S9J\Administrators), Hyper-V Administrators(WIN-JO4FNA86S9J\Hyper-V Admini…) / [추가(D)…]·[제거(R)] / Authenticated Users의 사용 권한: 전체 쓰기·일부 쓰기·공급자 쓰기·계정 사용·**원격으로부터 사용 가능**(빨간 박스)의 허용·거부 체크박스
- **p.115** (2.4 Hyper-V) — 3. Root\CIMV2 내 그룹 또는 사용자 이름에서 권한 확인 — 확대 캡처의 보안 대상은 `ROOT\virtualization`, Authenticated Users의 “원격으로부터 사용 가능”만 허용 체크
- **p.117** (2.4 Hyper-V) — “WIN-JO4FNA86S9J의 새 가상 컴퓨터에 대한 설정” 대화상자 — 왼쪽 트리: 하드웨어 > BIOS·CD에서 부팅·키 저장소 드라이브 사용 안 함·메모리 10240MB·프로세서 1개 가상 프로세서·IDE 컨트롤러 0(하드 드라이브 `새 가상 컴퓨터.vhdx`)·IDE 컨트롤러 1(DVD 드라이브)·SCSI 컨트롤러·네트워크 어댑터(연결되지 않음)·하드웨어 가속·**관리**(빨간 박스)·COM 1·COM 2 / 오른쪽 **고급 기능**: MAC 주소(동적(D)/정적(S), `00-00-00-00-00-00`)·**MAC 주소 스푸핑 사용(S)** 미체크(설명 “MAC 주소 스푸핑을 사용하면 가상 컴퓨터가 보내는 패킷의 원본 MAC 주소를 … 숨길 수 있습니다”)·**DHCP 가드 사용(D)** 미체크(설명 “DHCP 가드는 DHCP 서버가 권한 있는 가상 컴퓨터에서 보낸 DHCP 서버 메시지를 차단합니다”)
- **p.119** (2.4 Hyper-V) — 1. Hyper-V 관리자 → 해당 가상 OS 설정 → 네트워크 어댑터 → 고급 기능 → DHCP 가드
- **p.121** (2.4 Hyper-V) — 1. Hyper-V 관리자 → 해당 가상 OS 설정 → 네트워크 어댑터 → 고급 기능 → 라우터 가드
- **p.122** (2.4 Hyper-V) — 1. Hyper-V 관리자 → 해당 가상 OS 설정 → 네트워크 어댑터 → 고급 기능 → “라우터 알람

## ch17 — 서버·단말 OS CCE

- **p.170** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 로컬 정책 → 보안 옵션 →
- **p.171** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 로컬 정책 → 보안 옵션 →
- **p.172** (2.6 Server(Windows)) — 1. 시작 → 프로그램 → 관리도구 → 컴퓨터 관리 → 로컬 사용자 및 그룹 → 사용자 →
- **p.173** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 로컬 정책 → 보안 옵션 →
- **p.174** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 컴퓨터 관리 → 시스템 도구 → 로컬 사용자 및 그룹 →
- **p.176** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 계정 정책 → 계정 잠금 정책 →
- **p.177** (2.6 Server(Windows)) — 시작 → 실행 → cmd → net accounts /lockoutthreshold:5 명령어 실행
- **p.177** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 계정 정책 → 계정 잠금 정책 →
- **p.178** (2.6 Server(Windows)) — 시작 → 프로그램 → 로컬 보안 정책 → 계정 정책 → 암호 정책 → "최대 암호 사용 기간"
- **p.179** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 계정 정책 → 암호 정책 → "최대 암호
- **p.180** (2.6 Server(Windows)) — 시작 → 실행 → cmd → net user "계정명" 명령어를 입력하여 "암호 만료 날짜" 설정 확인
- **p.180** (2.6 Server(Windows)) — test 속성 · 원격 데스크톱 서비스 프로필 · 소속 그룹 · 전화 접속 로그인 · 원격 제어 · test · 전체 이름(F) · test user · 다음 로그온 시 사용자가 반드시 암호를 변경해야 함(M) · _ 사용자가 암호를 변경할 수 없음(C) · _ 암호 사용 기간 제한 없음(P) · 계정 사용 안 함(B) · _ 계정 잠겨 있음(O)
- **p.181** (2.6 Server(Windows)) — 시작 → 실행 → cmd → wmic useraccount where name="계정명" set
- **p.181** (2.6 Server(Windows)) — test 속성 · 원격 데스크톱 서비스 프로필 · 소속 그룹 · 전화 접속 로그인 · 원격 제어 · test · 전체 이름(F) · test user · ✓ 다음 로그온 시 사용자가 반드시 암호를 변경해야 함(M) · _ 사용자가 암호를 변경할 수 없음(C) · _ 암호 사용 기간 제한 없음(P) · 계정 사용 안 함(B) · _ 계정 잠겨 있음(O)
- **p.182** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 계정 정책 → 암호 정책 → "해독 가능한
- **p.183** (2.6 Server(Windows)) — c:tpsecedit /conf igure /cb C:cfg.sdb /cfg C;wctg.txt · 작업을 성공적으로 완료했습니다 · 자세한 정보는 windirssecur ity llogstiscesrv. log를 참조하십시오
- **p.183** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 계정 정책 → 암호 정책 → "해독 가능한
- **p.184** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 컴퓨터 관리 → 로컬 사용자 및 그룹 → 그룹 → Administrators
- **p.184** (2.6 Server(Windows)) — 시작 → 실행 → cmd → net localgroup administrators 명령어 실행
- **p.186** (2.6 Server(Windows)) — Admin$, IPC$ 등을 제외한 공유 폴더에 everyone 그룹으로 공유 금지 여부를 점검한다.
- **p.187** (2.6 Server(Windows)) — 컴퓨터 관리 → 공유 폴더 → 공유 — 콘솔 트리: 시스템 도구(작업 스케줄러·이벤트 뷰어·공유 폴더·로컬 사용자 및 그룹·성능·장치 관리자), 저장소(Windows Server 백업·디스크 관리), 서비스 및 응용 프로그램 / 가운데 목록 열: 공유 이름·폴더 경로·유형·클라이언트 연결 수·설명 — ADMIN$(C:\Windows)·C$(C:\Windows)·IPC$·**test(C:\test)**(빨간 박스) / 오른쪽 “test 속성” 대화상자 [일반][공유 사용 권한][보안]: 그룹 또는 사용자 이름 Everyone·Administrators(WIN-TUDGRXKVVQC\Administrators), Everyone의 사용 권한 모든 권한·변경·읽기가 모두 **허용** 체크
- **p.187** (2.6 Server(Windows)) — EX) net share test=C:\test /grant:test1,read /grant:test2,full
- **p.188** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 컴퓨터 관리 → 공유 폴더 → 공유 → 일반 공유 폴더 선택
- **p.189** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 컴퓨터 관리 → 공유 폴더 → 공유에서 기본 공유 확인
- **p.190** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 컴퓨터 관리 → 공유 폴더 → ‘공유’에서 불필요한
- **p.194** (2.6 Server(Windows)) — 시작 → 제어판 → 네트워크 및 공유 센터 → 어댑터 설정 변경 → 해당 네트워크 어댑터 선택
- **p.197** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → ‘서비스’에서 ‘Microsoft FTP Service’를 중지하고,
- **p.199** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → IIS(인터넷 정보 서비스) 관리자 → 사용중인 FTP 서비스 →
- **p.199** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → IIS(인터넷 정보 서비스) 관리자 → 사용중인 FTP 서비스 →
- **p.200** (2.6 Server(Windows)) — FTP IP 주소 및 도메인 제한에서 허용 및 거부 IP 설정 확인
- **p.200** (2.6 Server(Windows)) — FTP IP 주소 및 도메인 제한에서 허용 및 거부 IP 설정 확인
- **p.202** (2.6 Server(Windows)) — ("영역 전송 허용" 설정이 제한되어 있거나, 허용 시, "다음 서버로만" 으로 설정되어 있을 경우
- **p.202** (2.6 Server(Windows)) — ("영역 전송 허용" 설정이 제한되어 있거나, 허용 시, "다음 서버로만" 으로 설정되어 있을 경우
- **p.204** (2.6 Server(Windows)) — Windows 정보 · E Windows Server: 2016 · Microsoft Windows Server · 버전 1607(Os 빌드 14393.0) · © 2016 Microsoft Corporation All rights reserved · Windows Server 2016 Standard 운영 체제 및 해당 사용자 인터페이스는 미국 · 대한민국 및 기타 여러 나라에서 상표권 및 출원 중이거나 등록된 지적 재산권 · 에 의해 보호됩니다
- **p.204** (2.6 Server(Windows)) — Windows 정보 · Windows Server 2012 R2 · Microsoft Windows Server · 버전 6.3 (빌드 9600) · © 2013 Microsoft Corporation. All rights reserved · Windows Server 2012 R2 Standard 운영 체제 및 해당 사용자 인터페이스는 미 · 국, 대한민국 및 기타 여러 나라에서 상표권 및 출원 중이거나 등록된 지적 재 · 산권에 의해 보호됩니다
- **p.205** (2.6 Server(Windows)) — ※ 서비스팩이 존재하지 않는 경우, 최신 빌드 버전 적용 여부 확인
- **p.207** (2.6 Server(Windows)) — + 4 : 제이란 : 포토그럼 + 조그럴 % 가능 : 업데이트 1지 · 세미한 휴 · 프로그릴 새서 · 9 wio 기능 거기/표기 · 업데이트 설치 제거 · 에서 근적은 후계에 도는 는건 · 특하십시요 · 1 Nesst Wices)144844557에 대한 업내이트 · 프로그운 · Nesest Widow · 현재 설치원 업어이트 · 1개의 업대이트가 설치의모습니다 · Mortedf Capcafton · 실지 살짝 · 2018-10-30
- **p.208** (2.6 Server(Windows)) — Kaspersky Free 20.0.14.1085(m) · 데이터베이스 배포 날짜: 2020-12-22 오후 11:06 · 오후 4:0
- **p.211** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 서비스 → Remote Registry → 속성 에서 시작 유형을
- **p.211** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 서비스 → Remote Registry 서비스 구동 여부 확인
- **p.212** (2.6 Server(Windows)) — Kaspersky · Free · g 프라이버시 · 1 프로필 · 서브스크립션 활성화된 · 보안 설정 · 필수 보호 · 파밀 안티 바이러스 · 실행하거나 열고 저장하는 모든 파일을 감사합니다 · 안전 브라우징 · 엘라이드가 안전한지 확인하고 다운로드에서 바이러스를 차인 · 메일 안티 바이러스 · 이메일 클라이언트에서 보내고 있는 이메일을 감사합니다 · AMSI 보호 · 제자 애플리케이션이 표은 Merssoft 전티에이스턴 Wikore · AVElAnt rubeae Boan herface)를 통해 사동자 컴퓨티에 실 · 지원 마티 바
- **p.212** (2.6 Server(Windows)) — Kaspersky · Free · 4 프라이버시 · 서브스크립션 활성화될 · 보호 중입니다 · 자동 위점 탐지 · 죄신 데이터베이스 · 모든 추천 보기 · 최고의 보안을 갖췄다고 생각하시나요? 이걸 보면 생각이 달라지실 · 것입니다! · 지금 보기 · 빠른 검사 · 이 PC에서 활동 주적
- **p.213** (2.6 Server(Windows)) — 4 고객 서비스 · kasperSty · Kaspersky Free · 라이센스 키 · 운영 체제 · 데이터베이스 배포 날짜 · 애플리케이션 버전 · 오늘, 오전 1127 · 2115.8.493 · 이 애플리케이션은 유럽 연합(EU), 영국, 브라질, 베드남 또는 캘리포니아 지역에서 사용 · 할 수 없습니다. 다른 버전 · 자주 묻는 질문과 답변 · 사용자가 Kaspersky 고객 서비스 전문가에게 자주 하는 질문과 해당 답변입니다 · 애플리케이션 구성 팁 · 애플리케이션 구성 및 사용에 관한 글입니다 · 사용자와 전문가의 지원입니
- **p.214** (2.6 Server(Windows)) — 5AM 숙성 · 자세히 이전 버전 · 가제 이름 · CWindowsesystem32wcontigwsAM · 그를 또는 사용자 이름(G) · MASYSTEM · Administrators (WIN.RERAHCH106wAdministrators) · 사용 권한을 변경하려면 편집 을 클릭하십시오 · SYSTEM의 사용 권한(P) · 모든 권판 · 읽기 및 실정 · 특정 권한 · 특정 권한 및 고급 설정을 보려면 고급)를 클 · 하십시오
- **p.215** (2.6 Server(Windows)) — 삭제할 그룹 또는 계정명 명령어를 통해 SAM 파일 접근권한에 Administrator, System
- **p.216** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 로컬 정책 → 보안 옵션 → "시스템 종료
- **p.217** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 보안 옵션 → " 시스템 종료: 로그인하지
- **p.218** (2.6 Server(Windows)) — Mcg- Windows 메모장 · 파일(F) 편집(E) 서식(O) 보기( ) 도움말(H) · SeRemoteShutdownPrivilege = *5-1-5-32-544
- **p.218** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 로컬 정책 → 사용자 권한 할당 → “원격
- **p.219** (2.6 Server(Windows)) — c:tsecedit /configure /db C:wcfg.sdb /cfg C;tcfg.txt · 작업을 성공적으로 완료했습니다 · 자세한 정보는 wwindirsHisecur ityttlogstiscesrv. log를 참조하십시오
- **p.219** (2.6 Server(Windows)) — 로컬 보안 정책 콘솔(계정 정책·로컬 정책·고급 감사 정책 구성) + "원격 시스템에서 강제 종료" 속성 — Administrators 그룹만 등록, 사용자 또는 그룹 추가·제거 버튼
- **p.220** (2.6 Server(Windows)) — 보안 감사를 로그할 수 없는 경우 시스템 종료
- **p.221** (2.6 Server(Windows)) — 시작 → 제어판 → 관리도구 → 로컬 보안 정책 → 로컬 정책 → 보안 옵션 → “감사: 보안
- **p.221** (2.6 Server(Windows)) — c: secedit/configure/db C:wcfg.sdb /cfg C;wcfg.txt · 작업을 성공적으로 완료했습니다 · 자세한 정보는 wwindirsHisecur ityttlogstiscesry. log를 참조하십시오
- **p.223** (2.6 Server(Windows)) — 시작 → 제어판 → 관리도구 → 로컬 보안 정책 → 보안 옵션에서 “네트워크 액세스: SAM
- **p.224** (2.6 Server(Windows)) — 로컬 보안 정책 → 보안 옵션 / 대화상자 "네트워크 액세스: SAM 계정과 공유의 익명 열거 허용 안 함" — [사용(E)] 선택(사용 안 함(S)과 라디오 버튼 쌍)
- **p.226** (2.6 Server(Windows)) — 새로 만들기 → 다중 문자열 값 → AutoAdminLogon으로 이름 바꾸기 → 값 데이터 “0” 입력
- **p.228** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 로컬 정책 → 보안 옵션 → "장치 : 이동식
- **p.229** (2.6 Server(Windows)) — 시작 → 프로그램 → 관리도구 → 로컬 보안 정책 → 로컬 정책 → 보안 옵션 → "장치 : 이동식
- **p.232** (2.7 PC(Windows)) — 2) 실행하여 “최대 암호 사용 기간(일)”이 “90일” 이하로 설정되어 있는지 확인
- **p.232** (2.7 PC(Windows)) — ￭ 최대 암호 사용 기간 설정
- **p.233** (2.7 PC(Windows)) — 시작 → 실행(Win+r) → cmd → net accounts /MAXPWAGE:90 명령어를 입력
- **p.233** (2.7 PC(Windows)) — ￭ 로컬 보안 정책에서 최대 암호 사용 기간 설정
- **p.233** (2.7 PC(Windows)) — 컴퓨터 관리(로컬) → 로컬 사용자 및 그룹 → 사용자 → "Administrator 속성" — [암호 사용 기간 제한 없음(P)] 해제 상태(빨간 박스), 다음 로그온 시 암호 변경·암호 변경 불가 옵션 함께 표시
- **p.234** (2.7 PC(Windows)) — 1) 시작 → 실행(Win+r) → cmd → net accounts 명령어를 실행하여 “최소 암호 길이” 확인
- **p.234** (2.7 PC(Windows)) — ￭ 로컬 보안 정책에서 “최소 암호 길이”와 “암호는 복잡성을 만족해야 함” 값 확인
- **p.236** (2.7 PC(Windows)) — 1) 제어판 → Windows Tools(관리도구(큰 아이콘, 작은 아이콘)) → 컴퓨터 관리 → 공유
- **p.236** (2.7 PC(Windows)) — 1) 시작 → 실행(Win+r) → cmd → net share 명령어를 입력하여 불필요한 공유 폴더 확인
- **p.237** (2.7 PC(Windows)) — 1) 제어판 → Windows Tools(관리도구(큰 아이콘, 작은 아이콘)) → 컴퓨터 관리 → 공유
- **p.238** (2.7 PC(Windows)) — (해당 공유 파일 → 우클릭 → 속성 → 공유 → 고급 공유 → 권한)
- **p.238** (2.7 PC(Windows)) — ① 제어판 → 네트워크 및 공유 센터 → 고급 공유 설정에서 “암호 보호 공유 켜기” 설정
- **p.239** (2.7 PC(Windows)) — ① 시작 → 실행(Win+r) → 공유 폴더 PC 계정명 또는 IP 주소 입력
- **p.239** (2.7 PC(Windows)) — ① 시작 → 실행(Win+r) → 공유 폴더 PC 계정명 또는 IP 주소 입력
- **p.239** (2.7 PC(Windows)) — 변경 → 모든 네트워크에서 “암호로 보호된 공유” 켜기 설정
- **p.241** (2.7 PC(Windows)) — 2) 불필요한 서비스 → 서비스 상태 중지, 시작 유형 → 사용 안 함
- **p.242** (2.7 PC(Windows)) — ￭ 로컬 그룹 정책 편집기에서 Windows Messenger 실행 여부 확인
- **p.243** (2.7 PC(Windows)) — ￭ 로컬 그룹 정책 편집기에서 Windows Messenger 설정
- **p.244** (2.7 PC(Windows)) — 1) 시작 → 설정 → 업데이트 및 보안 → Windows 업데이트 → “업데이트 확인”, “업데이트
- **p.244** (2.7 PC(Windows)) — 1) 시작 → 설정 → 업데이트 및 보안 → Windows 업데이트 → “업데이트 확인”, “업데이트
- **p.249** (2.7 PC(Windows)) — 1) 제어판 → Windows Defender 방화벽(관리도구(큰 아이콘, 작은 아이콘))
- **p.249** (2.7 PC(Windows)) — 2) “Windows Defender 방화벽 사용” 설정
- **p.250** (2.7 PC(Windows)) — DWORD(32비트) 값 편집 / × / 값 이름(N): / EnableFirewall / 값 데이터(V): / 단위 / • 16진수(H) / O 10진수(D) / 확인 / 주소
- **p.251** (2.7 PC(Windows)) — 1) 바탕화면 → 마우스 우클릭 → 개인 설정 → 잠금 화면 → 화면 보호기에서 화면보호기 설정
- **p.252** (2.7 PC(Windows)) — 2) 대기 시간을 5분~10분 사이로 설정 후 “다시 시작할 때 로그온 화면 표시(R)” 체크
- **p.253** (2.7 PC(Windows)) — 1) 시작 → 설정 → 장치 → 자동 실행 → 모든 미디어 및 장치에 자동 실행 사용 설정 확인
- **p.254** (2.7 PC(Windows)) — 1) 시작 → 설정 → Bluetooth 및 장치 → 자동 실행 → 모든 미디어 및 장치에 자동 실행 사용
- **p.254** (2.7 PC(Windows)) — 1) 시작 → 설정 → Bluetooth 및 장치 → 자동 실행 → 모든 미디어 및 장치에 자동 실행 사용
- **p.255** (2.7 PC(Windows)) — 4) DisableAutoplay가 존재하지 않는 경우 DWORD(32비트) 값으로 생성 후 데이터 값
- **p.256** (2.7 PC(Windows)) — 1) 시작 → 실행(Win+r) → cmd → netsh wlan show profile 입력
- **p.264** (2.8 PC(MAC)) — 시스템 환경설정 → 사용자 및 그룹 — 왼쪽: 현재 사용자 KO SEONG JAE(관리자)·기타 사용자 Test User(표준)·방문 사용자(선택)·그룹 / 오른쪽 **방문자가 이 컴퓨터에 로그인하도록 허용** 체크(빨간 박스), 설명 “방문자 사용자가 로그인을 원하면 관리자가 손님 계정에 로그인할 수 있는 권한을 부여해야 합니다…” / 버튼 유예된 손님 접근 활성화·비활성화 / **방문자 사용자가 공유 폴더에 연결하도록 허용** 미체크(빨간 박스)
- **p.265** (2.8 PC(MAC)) — 자동 로그인 비활성화
- **p.266** (2.8 PC(MAC)) — 1) 시스템 환경설정 → 보안 및 개인 정보 보호 → 일반
- **p.267** (2.8 PC(MAC)) — 시스템 환경설정 → 공유 — 컴퓨터 이름 KO’s MacBook Pro, “로컬 네트워크에 있는 컴퓨터가 다음에 있는 사용자의 컴퓨터에 연결할 수 있음: KO’s-MacBook-Pro.local” / 왼쪽 서비스 목록: **파일 공유** 체크(빨간 박스)·화면 공유·프린터 공유·원격 로그인·원격 관리·원격 Apple 이벤트·인터넷 공유·Bluetooth 공유·콘텐츠 캐싱 / 오른쪽 “파일 공유: 켬”, “다른 사용자는 이 컴퓨터의 공유 폴더에 접근할 수 있고, 관리자는 smb://172.30.1.43의 모든 볼륨에 접근할 수 있습니다.” / 공유 폴더: KO SEONG… 파일 폴더(빨간 박스)·Test User의 공유 폴더 / 사용자: KO SEONG JAE 읽기 및 쓰기·Staff 읽기 전용·모두 읽기 전용 / [옵션…] 버튼
- **p.268** (2.8 PC(MAC)) — ￭ 터미널에서 파일 공유 중지
- **p.269** (2.8 PC(MAC)) — Finder → 응용 프로그램 — 아이콘 보기 목록: 한컴오피스 한글 2014 VP.app·홈.app·App Store.app·Automator.app·bypass.sh·CotEditor.app·Dashboard.app·FaceTime.app·Fantastical.app·Firefox.app·Google Chrome.app 등, **카카오톡.app**(빨간 박스, 2020년 10월 1일 오후 6:28·115.3MB) / 열: 이름·수정일·크기
- **p.270** (2.8 PC(MAC)) — 2) 상용 메신저 아이콘 우측 클릭 → 휴지통으로 이동 클릭
- **p.271** (2.8 PC(MAC)) — Apple 메뉴 → 이 Mac에 관하여 [개요][디스플레이][저장 공간][지원][서비스] — “macOS Mojave, 버전 10.14.6(18G7016)”(빨간 박스) / MacBook Pro (Retina, 13-inch, Early 2015)·프로세서 2.7 GHz Intel Core i5·메모리 8GB 1867 MHz DDR3·그래픽 Intel Iris Graphics 6100 1536 MB·일련 번호 C02RD27RFVH5 / [시스템 리포트…]·[소프트웨어 업데이트…] 버튼
- **p.271** (2.8 PC(MAC)) — 같은 “이 Mac에 관하여” 창에서 **소프트웨어 업데이트…** 버튼(빨간 박스) — 버전 표기는 10.14.6, 프로세서·메모리·일련 번호 동일, 하단 “TM 및 © 1983-2020 Apple Inc. 모든 권리 보유.”
- **p.272** (2.8 PC(MAC)) — 3) ”업데이트 확인“, ”사용 가능할 때 새로운 업데이트 다운로드“, ”시스템 데이터 파일 및
- **p.272** (2.8 PC(MAC)) — ※ 자동으로 Mac 최신으로 유지하기“의 경우, 호환성을 위해 체크박스 체크 권고
- **p.273** (2.8 PC(MAC)) — 시스템 환경설정 → 보안 및 개인 정보 보호 → **방화벽** 탭 — “**방화벽: 끔**”(빨간 박스), “이 컴퓨터의 방화벽이 현재 꺼져 있습니다. 이 컴퓨터로 들어오는 모든 연결이 허용됩니다.” / 탭: 일반·FileVault·방화벽(선택)·개인 정보 보호 / 버튼: 방화벽 켜기·방화벽 옵션… / 하단 “변경하려면 자물쇠를 클릭하십시오”
- **p.274** (2.8 PC(MAC)) — 1) 시스템 환경설정 → 보안 및 개인 정보 보호 → 방화벽 탭에서 “방화벽 켜기” 클릭
- **p.274** (2.8 PC(MAC)) — 1) 시스템 환경설정 → 보안 및 개인 정보 보호 → 방화벽 탭에서 “방화벽 켜기” 클릭
- **p.275** (2.8 PC(MAC)) — ￭ 시스템 환경설정에서 화면 보호기 및 암호 보호 설정 확인
- **p.276** (2.8 PC(MAC)) — 시스템 환경설정 → 데스크탑 및 화면 보호기 → 화면 보호기 탭 — 보호기 목록: 사진 전사·빈티지 프린트·Ken Burns·플래시·Flurry(선택)·아라베스크·초개 접질·메시지·iTunes 앨범 표지 / 하단 **화면 보호기 시작하기: 10분**(빨간 박스)·“사례와 함께 보기” 체크·“임의의 화면 보호기 사용하기” 미체크 / [화면 보호기 옵션…] 버튼
- **p.276** (2.8 PC(MAC)) — 2) 시스템 환경설정 → 보안 및 개인 정보 보호 → [일반] 탭에서 화면 보호기 시작 및 암호
- **p.277** (2.8 PC(MAC)) — 2) 시스템 환경설정 → 보안 및 개인 정보 보호 → [일반] 탭에서 “잠자기 또는 화면 보호기
- **p.278** (2.8 PC(MAC)) — "시스템 수준의 환경설정에 접근 시 관리자 암호 요구" 체크 / "자물쇠 로그인 비활성화" / "다음에서 다운로드한 앱 허용: App Store · App Store 및 확인된 개발자"
- **p.279** (2.8 PC(MAC)) — 1) 시스템 환경설정 → 보안 및 개인 정보 보호 → [일반] 탭에서 고급 버튼 클릭
- **p.280** (2.8 PC(MAC)) — 1) 시스템 환경설정 → 보안 및 개인 정보 보호 → [일반] 탭에서 앱 허용 수준 확인
- **p.281** (2.8 PC(MAC)) — 1) 시스템 환경설정 → 보안 및 개인 정보 보호 → [일반] 탭
- **p.282** (2.8 PC(MAC)) — 네드워크 · Bluetooth PAN · 연결 안 됨 · Thunde_It 브리지 · 연결 안됨 · Unicom HTTPS · 연결 만됨 · 상타: 면결됨 · WI-F sko 12에 연결되었고 IP 주소는 · 17220.10.2입니다 · Mi-F 끄기 · 네드워크 이름 · sika12 · 자동으로 이 네드워크에 연결 · 새로운 네트워크 연결 요청 · 알고 있는 네트워크에 자들으로 연결됩니다. 사물 가능한 · 알고 있는 네트워크가 없다면, 네트워크에 수동으로 연결해 · 아 합니다 · 메뉴 닥대에서 Wi-Fi 상태 보기 · 더 이상 번
- **p.283** (2.8 PC(MAC)) — 네트워크 · Bluetooth PAN · 연결 안 됨 · Thunde.‡ 브리지 · 연결 단 됨 · Unicorn HTTPS · 상태: 연결됨 · WIFi이(가) sjxo12에 연결되었고 IP 주소는 · 17220.10.2입니다 · WI-FI 끄기 · 네트워크 이름 · siko12 · 자동으로 이 네트워크에 연결 · 새로운 네트워크 연결 요청 · 알고 있는 네트워크에 자동으로 연결됩니다. 사용 가능한 · 알고 있는 네트워크가 얼다면, 네트워크에 수동으로 연결해 · 다 합니다 · 메뉴 막대에서 Wi-Fi 상태 보기 · 서비스 복제
- **p.283** (2.8 PC(MAC)) — 네트워크 · Bluetooth PAN · 연결 안 됨 · Thunde.‡ 브리지 · 연결 단 됨 · Unicorn HTTPS · 상태: 연결됨 · WIFi이(가) sjxo12에 연결되었고 IP 주소는 · 17220.10.2입니다 · WI-FI 끄기 · 네트워크 이름 · siko12 · 자동으로 이 네트워크에 연결 · 새로운 네트워크 연결 요청 · 알고 있는 네트워크에 자동으로 연결됩니다. 사용 가능한 · 알고 있는 네트워크가 얼다면, 네트워크에 수동으로 연결해 · 다 합니다 · 메뉴 막대에서 Wi-Fi 상태 보기 · 서비스 복제
- **p.284** (2.8 PC(MAC)) — 기본 설정 · 개인 불모 · ₩-F컵사기 · Avast Seeurty 14.7) · 확신 전에이트가 불사하게 있습니다 · 대지와 업에이트 날까 오늘 오전 184 · 지금 업데이트 · 지동 전에리트 커리 · 메뉴 모음에 6vs 아이폰 교시 · 전동의를 시작할 때 An Sect에는 볼거 · 바이러스 등의 앱이어트 시 3림 · 바다 고로그램에 들어 · 다른 이에지보다 연이 재료를 기능이나 드리지로 필을 맛 수 있습니다 · 법제사는 아직 알아에서 귀거를 분비가 되기 3인지와 1산 · 용들을 유지합니다
- **p.285** (2.8 PC(MAC)) — 1) 백신 프로그램 실행 → 핵심 실드 → ‘실시간 실드 기능‘ 활성화
- **p.286** (2.8 PC(MAC)) — 컴퓨터 이름 · KO'& Macook Pre · 로컬 너트워크에 있는 한 터가 다음에 있는 사용자의 전부터에 연결할 수 있음; · K0s-MacBoot-Pro looal · 화면 공유 · 프린터 공유 · 원격 코그만 · 원제 관리 · 원격 Apple 미벤트 · 인터넷 공유 · Bluetooth 공유 · 콘텐츠 개성 · 뭔적 로그엔: 금 · 원격 코그인을 사용하면 다른 업종지역 사용자가 8SH 및 SFTP를 사용하여 더 컴퓨터에 접근 · 할 수 있습니다 · 다른 사용자의 접근을 허용 · 모든 사용지 · 다음 사용자만 · Arimini
- **p.287** (2.8 PC(MAC)) — 1) 왼쪽 상단 Apple 아이콘 → 공유 → [원격 로그인], [원격 관리], [원격 Apple 이벤트] 기능
- **p.293** (2.9 PC(Linux)) — - 설정 → 사용자 → 자동 로그인 설정 확인

## ch18 — 관계형 DB CCE

- **p.320** (2.11 MS-SQL) — SQL Server "로그인 속성 - NT SERVICE\WmiPrvSE" — 서버 역할 목록(bulkadmin·dbcreator·diskadmin·processadmin·public·securityadmin·serveradmin·setupadmin·sysadmin) 중 sysadmin 체크
- **p.322** (2.11 MS-SQL) — 넘 도그건 확성 -50 · 페미시 신석 · ※ 서버 역할 · 1 스크립트 ② 도움말) · 로그인 이름(N) · O Windows 인증(H) · SUL sener Mets) · 암호 확인(C) · 이전 양호 지정( · 이젠 남호(O)) · J7 암호 정책 강제 적용(F) · 암호 만료 강제 적용(0) · 다음 로그인할 때 반드시 암호 변경(U)
- **p.323** (2.11 MS-SQL) — 2) 데이터베이스 별 → 보안 → 사용자 → guest 계정 오른쪽 마우스 → 패싯
- **p.324** (2.11 MS-SQL) — 1) SQL Server Management Studio → 개체 탐색기 → 데이터베이스
- **p.325** (2.11 MS-SQL) — 3) 아래 *비고) 시스템 확장 저장 프로시저 제한 목록의 프로시저 별 → 마우스 우클릭 → 속성

## ch20 — WAS·런타임 CCE

- **p.484** (2.24 IIS) — 1) Win + R → inermgr 명령어 입력 → 컴퓨터 이름 → 연결 → 사이트
- **p.488** (2.24 IIS) — 2.22. Apache · 2.23. Nginx · 2.24. IIS · 2.25. Tomcat · 2.26. Docker · 2.27. Kubernetes(Master) · 2.28. Kubernetes(Worker)
- **p.489** (2.24 IIS) — IIS 관리자 → 서버 선택 → 웹 사이트 → 요청 필터링 → 기능 열기 → 기능 설정 편집 →
- **p.490** (2.24 IIS) — IIS Home 속성 · 일반 공유 보안 이전 버전 사용자 지정 · 개체 이름 · C: Users · HDesktop lIS Home · 그룹 또는 사용자 이름(G) · SYSTEM · & LLL (DESKTOP-GKBIOVI LLL) · && Administrators (DESKTOP-GKBlOVIAdministrators) · 사용 권한을 변경하려면 편집 을 클릭하십시오
- **p.490** (2.24 IIS) — 1) IIS 관리자 → 서버 선택 → 웹 사이트 → 고급 설정 → 실제 경로 확인
- **p.492** (2.24 IIS) — 미사용 스크립트 매핑 제거
- **p.492** (2.24 IIS) — 1) IIS 관리자 → 서버 선택 → 웹 사이트→ 처리기 매핑 → 기능 열기
- **p.494** (2.24 IIS) — windows 모바일 핫스프 · G Wndows 백업 · 꼭 Windows 보안 서비스 · C Windows 업데이트 메디 · 0 Windows 참가자 서비스 · d Windows 카메라 프레이 · 속 Windows 푸시 알림 시! · 0 WinHTTP Web Prosy A · 0 Wired AuteConfig · C WLAN AutoConfig · M wMl Perfommance Adap · 꼭 Work Folders · M Workstation · World Wide Web Puble · d WAN AutoConfig · 4l 
- **p.495** (2.24 IIS) — Windows Image Ac · Windows Installer · Windows Management Ist · Windows Mried Realty Op · Windows Modules Installer · Windows Perception 서비스 · 1 Windown Percepton 시율 · 2 Wndown Presentation Fou · H Windows Proseis Actvabd · 1 Window Puth Natifisition · 1 Wndows Puth Toinsal 서 · Windows SeaNdh · 2h W
- **p.495** (2.24 IIS) — Windows Image Ac · Windows Installer · Windows Management Ist · Windows Mried Realty Op · Windows Modules Installer · Windows Perception 서비스 · 1 Windown Percepton 시율 · 2 Wndown Presentation Fou · H Windows Proseis Actvabd · 1 Window Puth Natifisition · 1 Wndows Puth Toinsal 서 · Windows SeaNdh · 2h W
- **p.669** (2.32 Node.js) — attackerdino Dinos-Web: /node/dina/views · extends layout · block content · 죄송합니다.(0T2 · 모청하신 페이지금 찾을 수 있습니다
- **p.669** (2.32 Node.js) — 브라우저 탭 "Dinos Node Server", 주소 192.168.2.40:6010 — 페이지 본문 "안녕하세요"와 "요청하신 페이지를 찾을 수 없습니다"(404)

## ch22 — 플랫폼·빅데이터 CCE

- **p.752** (2.38 BOSH(Director)) — 사용자 계정이 BOSH Director에 구성되어 있지 않은 경우, 디폴트 계정(admin) 자격증명을 통해 로그인이
- **p.752** (2.38 BOSH(Director)) — oSh US S · 새 비밀번호 입력 · 새 비밀번호 와인:******** · 'some-operator'사용자가 생성되었습니다

## ch23 — 네트워크·보안·스토리지 CCE

- **p.728** (2.36 정보보호시스템) — 2.36. 정보보호시스템 / 2.37. 스토리지 / 2.38. BOSH(Director) / 2.39. BOSH(UAA)
- **p.728** (2.36 정보보호시스템) — "이름:"·"암호:" 입력란과 "로그인" 버튼만 있는 로그인 창
- **p.728** (2.36 정보보호시스템) — 접근 프로파일 / 관리자 / 새로생성 / 이름 / 허가 / 내부(망) 호스트 IP / admin / 0.0.0.0/0, 0.0.0.0/0, 127.0.0.1/32 / prof_admin
- **p.729** (2.36 정보보호시스템) — 암호 수정: admin / 세 암호 / 암호 확인 / 확인 / 취소
- **p.730** (2.36 정보보호시스템) — 예시) 관리자, 운영자, 관제 등의 계정을 분리하여 권한 부여하고 있는지 확인
- **p.732** (2.36 정보보호시스템) — ￭ 보안장비에서 제공하고 있는 메뉴에서 접속 IP나 계정 제한 확인
- **p.733** (2.36 정보보호시스템) — 주소창 https://192.168.150.228:8443/ (인증서 오류 표시) / 메뉴: 파일(F)·편집(E)·보기(V)·즐겨찾기(A)·도구(T)·도움말(H)
- **p.734** (2.36 정보보호시스템) — 설정옵션 / 타임아웃설정 / 유휴시간 / 20 / (1-480 분) / 권한 부여 종료 / 15 / (1-480 분)
- **p.738** (2.36 정보보호시스템) — 유해 트래픽을 대응하기 위하여, 이상징후를 탐지하기 위한 24시간 모니터링 또는 이메일, SMS를 통한 경고
- **p.739** (2.36 정보보호시스템) — Innerbus LogCenter 대시보드 — 서버별 로그 수집 현황, 보안 이벤트 통계(High·Medium·Low 막대), 실시간 이벤트 목록, CPU·메모리·디스크 사용률 게이지
