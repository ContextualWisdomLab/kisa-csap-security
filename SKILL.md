---
name: kisa-csap-security
description: "Knowledge base from KISA's CSAP certification guide (2026.07), cloud vulnerability guide (2024), and incident analysis procedure (2010). Use for CSAP controls, CCE checks, cloud incident response, host/network/database forensics, and evidence handling.""
---

<!-- argument-hint: [topic, control ID (e.g. 10.1.2, 14.3.1), CCE product (e.g. ESXi, MySQL), or chapter number (ch01–ch29)] -->

# 클라우드 보안인증·취약점 점검·침해사고 분석 지식 베이스
**Author**: 한국인터넷진흥원(KISA) | **Sources**: 3 | **Pages**: ~1,225 | **Chapters**: 29 | **Generated**: 2026-12-02

## How to Use This Skill

- **Without arguments** — load the core CSAP frameworks and mental models below for immediate compliance and architecture decisions
- **With a topic or control ID** — ask about `KCMVP`, `멀티테넌시`, `10.1.2`, `하등급 SaaS`, `침해사고 신고`, or any indexed topic; read the matching chapter file before answering
- **With chapter** — ask for `ch01`–`ch15` for CSAP controls, `ch16`–`ch23` for CCE checks, or `ch24`–`ch29` for incident response, Windows/Linux/network/database forensics, and case patterns
- **With a CCE product** — ask about `ESXi`, `PAM 잠금 임계값`, `Default Bridge`, `SUID`, `xp_cmdshell`; the matching chapter has 진단 기준·명령·조치 방법
- **Quick judgment** — read [cheatsheet.md](cheatsheet.md) for grade/type applicability matrices, mandatory cycles, thresholds, and audit red flags

When asked about a specific control ID, audit evidence checklist, or failure case not covered in Core Frameworks below, read the relevant chapter file before answering.

---

## Core Frameworks & Mental Models

### 1. CSAP 4대 영역·유형·등급 매트릭스 (ch01)
CSAP은 관리적(48)·물리적(11)·기술적(47)·국가기관등(11) 총 117개 통제 풀에서 인증 유형별로 필요한 항목만 선별 적용하며, 유효기간은 **5년**이다.
- **기존 인증제**: IaaS 116개 / DaaS 110개 / SaaS 표준 79개 / SaaS 간편 31개
- **등급제(하)**: 하등급 IaaS 64개 / 하등급 SaaS 30개 (상·중등급은 별도 기준 마련 후 시행)
- **판단 규칙**: SaaS 간편(31개)과 하등급 SaaS(30개)를 같은 목록으로 오인하지 마라. 하등급 SaaS는 `14.3.2 보안관제 지원`과 `14.3.3 데이터 유출 방지`가 추가되고 `1.2.2·12.1.4·12.3.2`가 빠진다. 물리적 보호조치(8장)는 SaaS 전 유형에서 제외되지만, 기반 IaaS 사업자의 CSAP 인증으로 위임 증빙해야 한다.

### 2. 책임공유모델(SRM) 기반 통제 경계 (ch01, ch02, ch04)
클라우드 보안은 CSP가 인프라·플랫폼을, 이용자가 데이터·앱·접근권한을 분담한다.
- **용어 혼동 주의**: CSAP에서 **사용자(User)**는 클라우드시스템을 개발·운영·관리하는 CSP 내부 인력이고, **이용자(Customer)**는 서비스를 구매해 쓰는 공공기관·고객이다.
- **실무 규칙**: 정책서(1.1.1), 역할·책임(1.2.2), 자산대장(3.1.1), 공급망 계약(4.1.2), SLA(14.1.1)마다 CSP 책임과 이용자 책임을 경계선으로 명시하라. 경계가 모호한 영역은 심사에서 CSP 미이행으로 판정된다.

### 3. 거버넌스·인력·자산의 닫힌 생명주기 (ch02, ch03, ch04)
서류만 갖추고 운영 흔적이 끊기는 지점이 심사 결함의 절반을 차지한다.
- **정책·조직**: 예산·인력 권한을 가진 임원급 CISO를 지정·신고(1.2.1)하고, 연 1회 이상 정책 타당성을 검토해 `CISO 결재 → 최신본 배포 → 구버전 격리` 3종 세트로 닫아라(1.1.2~1.1.3).
- **인적보안**: `서약서 서명일 ≤ 계정 생성·최초 접속일` 게이트를 걸어라(2.1.1). 소규모 팀에서 개발·운영 직무 분리가 불가하면 `책임자 승인 + 상호 검토 + 상위관리자 모니터링 + 개인별 계정/로그` 4종 보완통제를 묶어라(2.1.3). 퇴사·계약만료 시 AD만 끄지 말고 VPN·출입증·클라우드 콘솔·외주 계정을 전수 회수하고 파기 확약서를 받아라(2.1.5, 2.2.3).
- **자산·위험관리**: 물리 서버만 적지 말고 하이퍼바이저·컨테이너 골든 이미지·Pod까지 대장에 넣어라(3.1.1). 연 1회 이상 CCE·CVE·시큐어코딩 점검(IaaS는 침투테스트 포함)과 위험평가를 돌리되, **법적 의무 사항(개인정보 암호화 등)은 절대 DoA 위험수용으로 넘기지 마라**(3.3.2, 3.3.4).

### 4. 3법 병행 사고·장애 대응 및 가용성 보증 (ch06, ch07, ch08)
클라우드 사고·중단 시 하나의 법령만 보면 과태료와 인증 결함이 동시에 터진다.
- **신고·통지 3축**: 정보통신망법(침해사고 인지 **24시간 이내** 과기정통부/KISA 신고), 클라우드컴퓨팅법(사고·유출·중단 **지체 없이** 이용자·과기정통부 통지, 접속화면 15일+ 게시), 개인정보 보호법(**72시간 이내** 정보주체 통지 및 1천 명+·민감/고유식별 1건+·외부 불법접근 시 기관 신고)을 동시 점검하라(5.2.1).
- **서비스 중단 임계치**: 클라우드컴퓨팅법 기준 **연속 10분 이상** 또는 **24시간 내 2회 이상·누적 15분 이상** 중단이면 법정 통지가 발동한다(6.1.2, 14.1.4).
- **가용성·감사**: BIA에서 산정한 RPO와 실제 백업 주기를 1:1 대조해 `백업 주기 ≤ RPO`를 맞추고(6.2.2~6.2.3), 운영 부서를 배제한 독립적 보안감사를 연 1회 이상 수행하라(7.2.1). 모의훈련은 3년 연속 같은 시나리오를 쓰면 부적합이다(5.1.3, 6.2.3).

### 5. 멀티테넌트 격리·책임추적성·네트워크 분리 (ch10, ch11, ch12, ch13)
기술적 보호조치의 핵심은 "테넌트 간 간섭 차단"과 "모든 행위의 개인 귀속"이다.
- **가상화·데이터 격리**: 동일 하이퍼바이저 VM 간 메모리 공유를 금지하고(9.1.3), SaaS는 최소 테이블 단위 이상으로 분리하라(NAS 디렉토리 권한 방식 불가, 12.1.4). 계약 해지 시 논리 삭제(Soft Delete)로 끝내지 말고 운영 DB·VM·스냅샷·백업·이용자 접속로그까지 완전 삭제 후 확인서를 발행하라(9.1.2, 12.1.6).
- **접근통제·로깅**: Terraform·Jenkins 등 DevOps 도구도 공용계정을 금지하고 유일 API 계정을 분리해 분기별 권한 검토에 넣어라(10.2.3, 10.3.1). 개인정보 접속기록은 5대 항목을 담아 **1년 이상**(5만 명+·민감/고유식별 **2년 이상**), 권한 부여·변경·말소 이력은 **3년 이상**, 관리콘솔 감사로그는 **1년 이상** 별도 저장소에 보관하라(7.2.2, 10.1.2).
- **네트워크·암호**: DMZ·DB·관리·개발·이용자 5대 망을 분리하고(11.1.5), 관리자 콘솔 `0.0.0.0/0`을 차단하라. 전송·저장은 보안강도 **112비트 이상**(TLS 1.2+, 대칭 128bit+, RSA 2048bit+, SHA-256+)을 쓰고, 암호키는 소스코드 하드코딩을 금지하며 KMS/HSM에 분리 보관하라(11.1.4, 12.3.1~12.3.2).

### 6. 공공 클라우드 필수 3요소: 사전인증·영역분리·관제 (ch14, ch15)
국가·공공기관 대상 서비스는 일반 클라우드 보안 위에 14장 요건이 얹힌다.
- **이중 만료일 추적**: 보안장비·암호제품은 **CC인증(또는 보안기능확인서) 만료일**과 **KCMVP 암호모듈 만료일**을 별도로 관리하라(14.1.2, 14.3.1).
- **국내 한정·영역분리**: 데이터센터와 운영 인력을 국내로 한정하고, 기존 인증제는 민간↔공공 **물리적 분리**, 등급제 하등급은 **논리적 분리 + 국외 리전 생성 차단 + 민간 운영자 공공 IAM 차단**을 적용하라(14.2.1, 14.3.3, 14.3.5).
- **비정상 통신경로 차단·관제**: Kubernetes `NetworkPolicy` 기본 차단으로 우회 통신을 막고(14.3.4), IaaS·DaaS·하등급은 정부보안관제체계 연계 기반을 제공하라(14.3.2).

### 7. CCE 점검 39종 제품군 매핑 (ch16~ch23)
「클라우드 취약점 점검 가이드(2024.06)」는 진단항목·항목설명·진단기준·진단방법·조치방법 5단 구성으로 39종 제품을 다룬다. 심사에서는 항목 개수보다 **어느 그룹이 비었는지**가 문제가 된다.
- **검증 근거**: 표 1~39 「진단 체크리스트」와 각 절의 도입 문장("~개 항목으로 구성된다")을 docling 표 추출 결과와 대조했다. 항목 합계 **504개**(2.1~2.9 179개 = 하이퍼바이저 73 + 서버·단말 106 / 2.10~2.39 325개)이며, 그룹별 개수(예: Xenserver 계정 7·파일 12·네트워크 5·정책 3·패치 6 = 33)도 표와 일치한다.
- **계층 순서**: 하이퍼바이저(ch16, 73항목) → 서버·단말 OS(ch17, 106항목) → DB(ch18) → NoSQL·검색(ch19) → WAS·런타임(ch20) → 컨테이너·K8s(ch21) → 클라우드 플랫폼·빅데이터(ch22) → 네트워크·보안·스토리지(ch23).
- **공통 실패 패턴**: 기본 계정·기본값(Default Bridge, SNMP `public`, `sa` 계정), 관리 인터페이스 상시 개방(ESXi Shell, MOB, FTP, WMI), 파일 권한을 "진단 통과"용으로 느슨하게 맞춤, 레거시 서비스(r계열·NIS·NetBIOS·RDS) 방치.
- **판단 규칙**: CCE는 설정 점검(CCE)과 알려진 결함(CVE)을 분리해 관리하라. CCE 항목은 골든 이미지·IaC로 재현 가능하게 만들고, CVE는 벤더 권고 대비 버전으로 증빙한다.

### 8. 침해사고 분석과 증거 연결 (ch24~ch29)
사고대응은 준비·탐지·초기대응·전략·조사·보고·복구의 7단계로 관리한다. 조치와 인수인계를 기록하고, 종료 전 휘발성 증거를 우선 확보하되 공격 확산 억제와 업무 영향을 함께 고려해 승인된 대응전략을 따른다.
- **호스트 분석**: Windows/Linux의 프로세스·계정·네트워크·자동실행·파일 흔적을 교차 확인한다. 감염 호스트의 명령과 로컬 로그는 조작됐을 수 있으므로 원격 로그·기준선·네트워크 기록과 대조한다.
- **네트워크·DB 분석**: 트래픽 통계로 이상 세션을 좁힌 뒤 필요한 패킷을 확인한다. DB 계정·권한·감사 흔적은 웹 요청과 애플리케이션 연결, DB 호스트 증거에 연결한다.
- **복구 판단**: 악성 파일 삭제만으로 종결하지 않는다. 최초 진입점·지속성·연동 시스템·동일 취약점과 복구 후 모니터링까지 확인한다. 2010년 안내서의 도구·명령은 현재 환경에 그대로 적용하지 말고 유효성을 검증한다.

---

## Chapter Index

| # | Title | Key Frameworks |
|---|---|---|
| [ch01](chapters/ch01-overview.md) | 제1장 클라우드컴퓨팅서비스 보안인증 개요 | CSAP 4대 영역·유형/등급 매트릭스, 책임공유모델(SRM) 경계 |
| [ch02](chapters/ch02-policy-and-organization.md) | 1. 정보보호 정책 및 조직 (1.1~1.2) | 정책-시행문서 생명주기(1.1.1~1.1.3), CISO 거버넌스·SRM R&R(1.2.1~1.2.2) |
| [ch03](chapters/ch03-human-resource-security.md) | 2. 인적보안 (2.1~2.3) | 내부인력 생명주기·직무분리(2.1), 외부인력 13대 계약·8대 만료(2.2), 교육 PDCA(2.3) |
| [ch04](chapters/ch04-asset-and-risk-management.md) | 3. 자산관리 (3.1~3.3) | 자산 식별·등급화(3.1), 변경관리 3단계 루프(3.2), 위험관리·CCE/CVE 점검(3.3) |
| [ch05](chapters/ch05-supply-chain-management.md) | 4. 서비스 공급망 관리 (4.1~4.2) | 공급망 위험 식별·다자간 계약 통제(4.1), 공급망 변경관리·모니터링(4.2) |
| [ch06](chapters/ch06-incident-management.md) | 5. 침해사고 관리 (5.1~5.3) | 7단계 대응·훈련(5.1), 3법 병행 신고·통지 매트릭스(5.2), 사후관리·횡전개(5.3) |
| [ch07](chapters/ch07-service-continuity.md) | 6. 서비스 연속성 관리 (6.1~6.2) | 4단계 장애대응·법정 중단 통지(6.1), 3-2-1 소산백업·BIA·DR 시연(6.2) |
| [ch08](chapters/ch08-compliance-and-audit.md) | 7. 준거성 (7.1~7.2) | 법령·정책·SLA 증적 관리(7.1), 독립적 보안감사·관리콘솔 감사로그(7.2) |
| [ch09](chapters/ch09-physical-security.md) | 8. 물리적 보안 (8.1~8.2) | 3단계 보호구역·보안 케이지·출입통제(8.1), 보호설비·장비 생애주기(8.2) |
| [ch10](chapters/ch10-virtualization-security.md) | 9. 가상화 보안 (9.1~9.2) | 가상자원 회수·DaaS 초기화(9.1), 하이퍼바이저·공개서버·API 연관성 분석(9.1~9.2) |
| [ch11](chapters/ch11-access-control.md) | 10. 접근통제 (10.1~10.3) | 접근통제·개인정보 5대 로깅(10.1), 특수권한·분기 재검토(10.2), MFA·패스워드(10.3) |
| [ch12](chapters/ch12-network-security.md) | 11. 네트워크 보안 (11.1) | 5대 망분리·긴급 원격운영 7중 통제(11.1.1·11.1.5), TLS 1.2+·무선통제(11.1.4·11.1.6) |
| [ch13](chapters/ch13-data-protection-and-encryption.md) | 12. 데이터 보호 및 암호화 (12.1~12.3) | 멀티테넌트 분리·완전폐기(12.1), 저장/이동매체 통제(12.2), 암호키 수명주기(12.3) |
| [ch14](chapters/ch14-system-development-and-acquisition.md) | 13. 시스템 개발 및 도입 보안 (13.1~13.4) | S-SDLC·Stratum 2/3 NTP(13.1), 환경분리·형상관리(13.2), 외주·도입 인수(13.3~13.4) |
| [ch15](chapters/ch15-public-sector-requirements.md) | 14. 국가기관등의 보안요구사항 (14.1~14.3) | SLA·CC/KCMVP·DaaS 5종 SW(14.1·14.3.1), 국내한정·영역분리(14.2·14.3.5), 관제·시스템격리(14.3) |
| [ch16](chapters/ch16-cce-hypervisors.md) | CCE 2.1~2.4. 하이퍼바이저 (KVM·XenServer·ESXi·Hyper-V, 73항목) | 4계층 방어선(계정·관리평면·가상네트워크·패치), ESXi Shell 3종, 가상스위치 3정책, Default Bridge, DHCP/라우터 가드 |
| [ch17](chapters/ch17-cce-server-and-pc-os.md) | CCE 2.5~2.9. 서버·단말 OS (Linux 36·Windows 32·PC 3종 38, 106항목) | OS 하드닝 5계층, 복잡도(3종 8자리/2종 10자리)·잠금 5회, SUID/world writable, r계열·NIS·NetBIOS, 단말 행위 통제 |
| [ch18](chapters/ch18-cce-rdbms.md) | CCE 2.10~2.21. 관계형 DB (MySQL·MS-SQL·PostgreSQL·Cubrid·SQLite·Tibero·Oracle) | RDBMS 4대 방어선, `validate_password`·SCRAM, `xp_cmdshell`·`PUBLIC`, 파일 권한 640/700 |
| [ch19](chapters/ch19-cce-nosql-and-search.md) | CCE 2.12~2.20. NoSQL·검색·시계열 DB (Redis·Elasticsearch·MongoDB·CouchDB·InfluxDB) | 무인증 접속 차단, 인덱스·검색 API 노출, 키스페이스·밸류 최소권한 |
| [ch20](chapters/ch20-cce-web-was-and-runtimes.md) | CCE 2.22~2.32. 웹·WAS·런타임·메시징 (Apache·Nginx·IIS·Tomcat·PHP·RabbitMQ·Node.js) | 디렉터리 리스팅·심볼릭 링크, 관리 콘솔 접근제한, 불필요 모듈·샘플 제거, 시크릿 하드코딩 |
| [ch21](chapters/ch21-cce-containers-and-kubernetes.md) | CCE 2.26~2.28. 컨테이너·오케스트레이션 (Docker·K8s Master/Worker) | root 컨테이너·소켓 마운트, kubelet 익명 인증·`--anonymous-auth`, 감사로그·etcd 접근 |
| [ch22](chapters/ch22-cce-cloud-platform-and-bigdata.md) | CCE 2.29~2.34·2.38~2.39. 클라우드 플랫폼·분산스토리지·빅데이터·PaaS (OpenStack·Ceph·Hadoop·BOSH) | Keystone 무제한 토큰, Swift/S3 ACL, HDFS 신뢰 경계, BOSH credential 관리 |
| [ch23](chapters/ch23-cce-network-security-and-storage.md) | CCE 2.35~2.37. 네트워크·정보보호시스템·스토리지 장비 | 기본 계정·평문 관리 프로토콜(HTTP/Telnet/SNMPv1/v2), 로그 미전송, 불필요 서비스 |
| [ch24](chapters/ch24-incident-response-lifecycle.md) | 침해사고 대응 생명주기 | 대응 7단계, 초동 분류, 증거 보전·복구 판단 |
| [ch25](chapters/ch25-live-forensics.md) | 라이브 포렌식과 Windows 사고 분석 | 휘발성 정보, 프로세스 계보, 실행 흔적 교차검증 |
| [ch26](chapters/ch26-linux-forensics.md) | Linux 침해사고 분석 | 휘발성 정보, 계정·로그·파일 무결성 |
| [ch27](chapters/ch27-network-forensics.md) | 네트워크 침해사고 분석 | 측정 구간, 패킷·세션 분석, 공격 트래픽 가설 |
| [ch28](chapters/ch28-database-forensics.md) | 데이터베이스 침해사고 분석 | DB 인증·권한·감사, 웹-DB-호스트 경로 |
| [ch29](chapters/ch29-incident-case-patterns.md) | 침해사고 사례에서 읽는 분석 패턴 | 웹 변조·C&C·ARP Spoofing 사례, 재발 방지 |

---

## Topic Index

- **3-2-1 백업 / 소산 보관** → ch07, ch13
- **API 보안 / 연관성 분석** → ch10
- **BIA / RTO / RPO / DR 모의훈련** → ch01, ch07
- **CAB / 형상관리 / 개발·운영 환경 분리** → ch14
- **CCE / CVE / 소프트웨어 보안약점 / 침투테스트** → ch01, ch04, ch14
- **CC인증 / 보안기능확인서 / KCMVP 검증필 암호모듈** → ch01, ch15
- **CISO 지정·신고 / 정보보호 조직** → ch02
- **DaaS (Pooled·Dedicated 초기화 / 필수 가상 SW 5종)** → ch10, ch11, ch12, ch15
- **DevOps 자동화 계정 (Terraform·Jenkins·GitLab)** → ch11, ch14
- **DoA (허용 가능한 위험수준) / 위험평가** → ch04
- **K8s NetworkPolicy / 비정상 통신경로 / 시스템 격리** → ch15
- **NTP 시각 동기화 (Stratum 2/3)** → ch14
- **OVF / OVA / 상호운용성·이식성** → ch10
- **SLA / 법령 준수 / 독립적 보안감사** → ch08, ch15
- **가상자원 관리·회수 / 하이퍼바이저 보안** → ch04, ch10
- **개인정보 접속기록 (5대 항목·1~2년 보관) / 접근권한 이력 (3년)** → ch01, ch08, ch11, ch14
- **공급망 관리 / 다자간 협약 / 6개월 미만 공급자** → ch05
- **국외 유출 방지 / 국내 한정 / 민간·공공 영역분리** → ch15
- **네트워크 5대 망분리 / 긴급 원격운영 7중 예외 / 무선 AP** → ch12
- **데이터 완전삭제 (NIST SP 800-88r2) / 폐기 확인서** → ch09, ch10, ch13
- **멀티테넌시 격리 (테이블 분리·Object/Block Storage)** → ch01, ch10, ch13
- **물리적 보호구역 (접견·제한·통제) / 보안 케이지 / 보호설비** → ch09
- **사용자(CSP) vs 이용자(고객) / 책임공유모델(SRM)** → ch01, ch02, ch04, ch13
- **암호 정책 (112비트·TLS 1.2+) / KMS·HSM / 암호키 교체** → ch12, ch13, ch15
- **외부인력 13대 계약·8대 만료 / 비밀유지서약서 / 파기 확약서** → ch03
- **장애대응 / 법정 서비스 중단 통지 (10분·15분 / 30분·45분)** → ch06, ch07, ch15
- **정보보호 교육 / 불참자 보강 / 평가·개선** → ch03
- **정부보안관제체계 연계** → ch15
- **직무 분리 및 보완통제 / 주요 직무자** → ch03
- **침해사고 대응 7단계 / 초동 분류 / 복구 검증** → ch06, ch24, ch29
- **침해사고 3법 신고·통지 (24h·72h·지체없이) / 모의훈련** → ch06
- **특수권한 / 장기 미사용 계정 (3개월) / MFA / 패스워드** → ch11
- **포렌식 / 휘발성 증거 / 인수인계 / 시간 기준선** → ch24–ch29
- **네트워크 패킷 / NAT / DoS·스캔 트래픽 분석** → ch27
- **DB 사고 / 계정·권한 / 웹-DB 연계 / 감사로그** → ch18, ch28
- **웹쉘 / 악성코드 삽입 / C&C / ARP Spoofing** → ch27, ch29
- **Windows·Linux 라이브 분석 / 지속성 / 루트킷** → ch25–ch26, ch29
- **하등급 IaaS / 하등급 SaaS / SaaS 간편·표준 비교** → ch01, ch15

### CCE 점검 (클라우드 취약점 점검 가이드 2024.06)

- **ESXi Shell / MOB / VIB / 가상스위치 3정책 / Default Bridge** → ch16
- **Hyper-V MAC 스푸핑·DHCP 가드·라우터 알람 가드 / WMI 원격 실행** → ch16
- **XenServer xsconsole·SU 제한·Guest VM 네트워크 분리** → ch16
- **패스워드 복잡도(3종 8자리/2종 10자리) · 계정 잠금 5회(`pam_faillock`)** → ch17
- **SUID/SGID/Sticky · world writable · `.rhosts`/`hosts.equiv` · r계열·NIS·automountd** → ch17
- **Administrator 이름 변경 · SAM 접근통제 · 해독 가능한 암호화 · NetBIOS · RDS · 기본 공유** → ch17
- **단말 통제(화면보호기·자동 로그인·이동식 미디어·무선랜·공유 폴더)** → ch17
- **RDBMS CCE (`validate_password`·`xp_cmdshell`·`PUBLIC`·SQLCipher)** → ch18
- **NoSQL CCE (Redis 무인증·Elasticsearch API·MongoDB 인증)** → ch19
- **WAS·런타임 CCE (디렉터리 리스팅·관리 콘솔·샘플 앱)** → ch20
- **컨테이너 CCE (root 컨테이너·kubelet 익명 인증·etcd)** → ch21
- **플랫폼 CCE (Keystone·Swift ACL·HDFS·BOSH credential)** → ch22
- **장비 CCE (SNMP community·Telnet/HTTP·기본 계정)** → ch23

---

## Supporting Files

- [glossary.md](glossary.md) — CSAP 핵심 용어 및 영문 약어 사전 (알파벳·가나다순)
- [patterns.md](patterns.md) — 심사·아키텍처·침해사고 대응용 실무 패턴
- [cheatsheet.md](cheatsheet.md) — 유형·등급 매트릭스, 의사결정 규칙, 필수 주기·임계치, 심사 단골 레드플래그
- [figures.md](figures.md) — 원본 PDF 도식·화면 캡처 OCR 인덱스(2026·2024 자료 3,831장 전수 + 2010 자료 후보 83장 선별 OCR)
- [appendix-cce-checklists.md](appendix-cce-checklists.md) — **CCE 39개 제품 실무 점검표 504항목**(2.1~2.39): 구분·진단 항목·진단기준(양호)·조치방법 4열, 요약은 진단기준 392건·조치 **504건 전량** 채움
- [checklist-cce-504.md](checklist-cce-504.md) — 위 부록을 **점검 순서(2.1→2.39)대로 편성한 실행용 체크박스 목록**: 항목마다 ID·양호 기준·조치 한 줄

---

## Scope & Limits

이 스킬은 한국인터넷진흥원(KISA)의 세 문서를 구조화한 지식 베이스입니다.
- 「클라우드서비스 보안인증기준 해설서(2026.07)」 291쪽 → ch01~ch15 (CSAP 통제기준·심사 해설)
- 「클라우드 취약점 점검 가이드(2024.06)」 766쪽, 39종 제품 → ch16~ch23 (CCE 진단기준·진단방법·조치방법)
- 「제2010-8호 침해사고 분석 절차 안내서」 168쪽 → ch24~ch29 (대응 생명주기·호스트/네트워크/DB 분석·사례)

해설서 내 법령·고시(클라우드컴퓨팅법, 정보통신망법, 개인정보 보호법 등)는 2026년 7월 발간 기준이므로 실제 심사 전 최신 개정 여부를 확인해야 합니다. CCE 점검 항목은 제품 버전에 따라 명령·메뉴 경로가 달라지므로 대상 버전의 벤더 문서와 함께 확인하세요. 침해사고 분석 안내서는 2010년 문서라 도구·명령·제품별 설정은 현행 환경과 조직의 증거 보존 절차를 확인한 뒤 참고해야 합니다.

> **이미지 처리 안내**: 해설서와 취약점 점검 가이드에서는 `pdfimages`로 추출한 이미지 3,831장을 전수 OCR로 정리했습니다. 침해사고 안내서는 451개 이미지 객체 중 크기가 큰 후보 83개를 선별 OCR했고, 75개에서 텍스트가 검출됐습니다. 그중 분석에 유용한 화면과 도식을 [figures.md](figures.md)에 요약했습니다. 따라서 2010 자료의 이미지를 전수 OCR한 것은 아닙니다.
>
> **원문 대조 완료**: 앞의 두 PDF 이미지 인덱스 수록 198건 중 128건은 같은 페이지의 PDF 텍스트 레이어 원문으로 교체했고, 남은 70건은 이미지 전용 화면이라 3중 OCR(Vision 원본·업스케일 + RapidOCR)로 교차 판독해 정리했습니다. 2010 자료는 페이지 문맥과 OCR을 대조해 구조가 분명한 화면·도식만 요약했으며, 오래된 도구·명령·주소·파일명은 현행 지침이나 IOC로 취급하지 않습니다.
