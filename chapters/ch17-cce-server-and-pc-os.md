# Chapter 17: 클라우드 CCE 취약점 점검 — 서버·단말 OS (Linux, Windows, PC 3종)

## Core Idea

서버·단말 OS CCE 점검의 본질은 **"기본값으로 열려 있는 것을 닫는 일"** 이다. OS는 설치 직후 가장 편한 상태로 열려 있고, 그 편의가 곧 공격면이다. KISA 「클라우드 취약점 점검 가이드(2024.06)」는 2.5~2.9에서 Server(Linux) 36개, Server(Windows) 32개, PC(Windows) 11개, PC(Mac) 15개, PC(Linux) 12개 총 **106개 점검 항목**을 정의한다. 서버는 중앙 통제·감사·서비스 표면이, 단말은 사용자 행위·물리 접근·주변기기가 점검 축이다. 두 축을 섞으면 서버에 화면보호기를 요구하거나 단말에 SUID 점검을 들이대는 증적 공백이 생긴다.

## Frameworks Introduced

### 1. OS 하드닝 5계층 프레임워크
- **When to use**: CSAP 3.3.2 정기 취약점 점검, 서버·단말 골든 이미지(Kickstart/Autoinstall, Windows GPO/Intune, macOS MDM) 베이스라인 수립, 신규 노드 프로비저닝 시 적용한다.
- **How**:
  1. **계정·패스워드 경계(Identity)**: `root` 원격 접속 제한, 패스워드 복잡도(`3종 8자리 이상` 또는 `2종 10자리 이상`), 계정 잠금 임계값 **5회 이하**, 최대 사용기간, 패스워드 파일 보호(`/etc/shadow`, Windows `해독 가능한 암호화` 미사용), Administrator 이름 변경·Guest 비활성·불필요 계정 제거.
  2. **파일·디렉터리 권한(File Integrity)**: `/etc/passwd`·`/etc/shadow`·`/etc/hosts`·`/etc/(x)inetd.conf`·`/etc/syslog.conf`·`/etc/services`·cron 소유자·권한, root 홈 디렉터리, SUID/SGID/Sticky bit 파일, world writable 파일, 시작·환경파일, `.rhosts`·`hosts.equiv` 제거.
  3. **불필요 서비스·프로토콜 제거(Surface Reduction)**: Finger, Anonymous FTP, r계열(rlogin/rsh/rexec), DoS 취약 서비스(echo/discard/daytime/chargen), NFS·automountd·RPC·NIS, tftp/talk, Sendmail 오픈 릴레이, DNS Zone Transfer, NetBIOS, RDS(Remote Data Services), 하드디스크 기본 공유.
  4. **패치·백신·로그(Patch & Audit)**: 최신 보안 패치·서비스팩·Hot Fix·벤더 권고, 백신 설치·업데이트·실시간 감시, 로그 정기 검토·백업, 보안 감사 로그.
  5. **단말 행위 통제(Endpoint Behavior)**: 화면보호기 대기시간·복귀 암호, 자동 로그인 금지, 공유 폴더 제거, 상용 메신저 제한, OS 방화벽, 이동식 미디어 자동실행 차단, 비인가 무선랜 금지.
- **Why it works / Failure mode**: 복잡도 정책만 걸고 `pam_faillock`을 빼면 무작위 대입이 그대로 통한다. `chmod`만 맞추고 world writable 파일을 남기면 일반 계정이 시스템 파일을 덮어쓴다. 다섯 계층은 각각 독립된 우회로라서 한 세트로 닫아야 한다.

### 2. 서버(중앙통제·감사) vs 단말(사용자 행위·물리) 차등 점검 프레임워크
- **When to use**: 동일 OS라도 서버와 단말의 증적 양식·자동화 스크립트를 나눠 설계할 때 사용한다.
- **How**:
  1. **Server 계열(Linux 36개, Windows 32개)**: 다중 사용자·서비스 노출·감사 책임이 핵심이다. 파일 권한 매트릭스, 서비스 비활성화 목록, `root`/Administrator 원격 접속 통제, 보안 감사·SAM 접근 통제, 백신·로그 검토가 주를 이룬다.
  2. **PC 계열(Windows 11개, Mac 15개, Linux 12개)**: 1인 사용·물리 접근·매체 반입이 핵심이다. 패스워드 주기·기관 정책 일치, 자동 로그인 금지, Guest 비활성, 화면보호기, OS 방화벽, 이동식 미디어, 무선랜, 상용 메신저, 앱 보안 설정이 주를 이룬다.
- **Why it works / Failure mode**: 서버 점검표를 단말에 적용하면 "관리자 그룹 최소화" 같은 항목이 의미를 잃고, 단말 점검표를 서버에 적용하면 감사·서비스 표면 항목이 통째로 빠진다. 대상 성격이 점검 축을 결정한다.

## Key Concepts

- **PAM 복잡도(`pam_pwquality` / `pwquality.conf`)**: 패스워드 복잡도 강제 모듈. 기준은 **영문 대소문자·숫자·특수문자 중 3종 조합 8자리 이상, 또는 2종 조합 10자리 이상**이며, 미충족 시 취약이다.
- **계정 잠금 임계값(`pam_faillock` / `pam_tally2`)**: 로그인 실패 임계값 **5회 이하** 설정. Debian 계열은 `/etc/pam.d/common-auth`, RedHat 계열은 `/etc/pam.d/system-auth`에서 확인하며, 파일을 직접 수정하기보다 `pam_faillock` 명령 사용을 권고한다.
- **`/etc/shadow` 보호**: 패스워드 해시 분리 저장. 기준은 **소유자 root + 권한 `400(-r--------)` 이하**이며, 소유자가 root가 아니거나 400을 초과하면 취약이다.
- **SUID / SGID / Sticky bit**: 실행 시 소유자·그룹 권한으로 동작하는 비트. `find / -perm -4000`으로 전수 목록을 만들고 업무상 불필요한 항목을 제거한다.
- **world writable 파일**: 모든 사용자가 쓰기 가능한 파일·디렉터리. `find / -perm -2 -type f`로 확인하며, 존재 시 무결성 훼손 경로가 된다.
- **`.rhosts` / `hosts.equiv`**: 호스트 신뢰 기반 무암호 인증 파일. 사용 금지가 기준이며, 존재만으로 취약이다.
- **r계열 서비스(rlogin/rsh/rexec)**: 평문·호스트 신뢰 기반 원격 접속. 비활성화 대상이다.
- **NIS / automountd / RPC**: 레거시 디렉터리·마운트 서비스. 사용하지 않으면 제거하고, 사용 시 접근통제를 건다.
- **DNS Zone Transfer**: 인가되지 않은 서버로 존 전체를 전송하는 설정. 허용 IP 한정이 기준이다.
- **SAM 파일 접근 통제 / SAM 익명 열거(Windows)**: 계정·해시 저장 파일. 익명 열거를 막고 접근 권한을 제한한다.
- **해독 가능한 암호화(Windows)**: "Store passwords using reversible encryption" 옵션. 평문에 준하는 저장이므로 사용하지 않는다.
- **Autologon / 화면보호기 / 이동식 미디어 자동실행(PC)**: 단말 행위 통제 3종. 자동 로그인 금지, 화면보호기 대기시간·복귀 암호, CD/DVD/USB 자동실행 차단이 기준이다.
- **앱 보안 설정(Mac)**: 시스템 수준 환경설정 접근 시 관리자 암호 요구, Gatekeeper 등 앱 실행 통제.

## Mental Models

- **"OS는 설치 직후가 최악"**: 초기 설정은 편의 최대·보안 최소다. 점검은 "무엇을 추가했나"가 아니라 "무엇이 아직 열려 있나"를 찾는 작업이다.
- **"서버는 다중 사용자, 단말은 단일 사용자"**: 같은 Linux라도 서버는 파일 권한·서비스, 단말은 자동 로그인·매체 통제가 우선이다.
- **"계정·권한·서비스·패치·행위, 다섯 축 중 하나만 비어도 증적이 깨진다"**: 심사는 항목별 양호/취약이지만 실제 공격은 축 사이를 오간다.
- **"레거시 서비스는 '안 쓰는데 켜져 있는' 것이 문제"**: 상용 메신저·r계열·NIS처럼 업무와 무관한 서비스는 켜져 있는 것 자체가 증적 부적합이다.

## Anti-patterns

- **복잡도만 설정하고 잠금 임계값 미설정**: 무작위 대입이 그대로 통과한다. 항상 한 세트로 점검한다.
- **`chmod 644 /etc/shadow`**: 진단 스크립트가 통과하도록 권한을 "맞추는" 행위. 기준은 `400`(또는 `000`)이며, 느슨하게 맞추면 즉시 취약이다.
- **SUID 목록만 제출하고 제거 계획 없음**: 목록 나열은 증적이 아니다. 불필요 항목 제거 결과와 예외 사유를 함께 낸다.
- **단말에 서버 점검표 적용**: 자동 로그인·매체 통제 항목이 빠져 단말 영역이 통째로 미점검으로 남는다.
- **패치 항목을 "서비스 영향"으로 상시 위험수용**: 법적·인증 의무다. 벤더 권고 근거와 재점검 일정을 남긴다.

## Code Examples

Linux — 계정·패스워드 정책 점검:

```bash
cat /etc/securetty                                  # root 콘솔 접속 허용 여부
cat /etc/ssh/sshd_config | grep PermitRootLogin      # root 원격 접속 제한
cat /etc/pam.d/system-auth       | grep -v "^#"     # RedHat 계열 복잡도·잠금
cat /etc/security/pwquality.conf | grep -v "^#"     # Debian 계열 복잡도
cat /etc/pam.d/common-auth       | grep deny        # Debian 계열 잠금 임계값
cat /etc/pam.d/system-auth       | grep deny        # RedHat 계열 잠금 임계값
```

Linux — 파일 권한·특수 비트 전수 점검:

```bash
ls -al /etc/passwd /etc/shadow /etc/group /etc/hosts
find / -perm -4000 -type f 2>/dev/null              # SUID
find / -perm -2000 -type f 2>/dev/null              # SGID
find / -perm -2 -type f 2>/dev/null                 # world writable
ls -al /root/.rhosts /etc/hosts.equiv 2>/dev/null   # 존재 자체가 취약
ls -l /etc/cron* /var/spool/cron
```

Windows — 점검 경로(명령·GUI 혼용):

```text
Administrator 계정 이름 변경 : 로컬 보안 정책 → 보안 옵션 → "Administrator 계정 이름 바꾸기"
계정 잠금 임계값(5회 이하)   : 로컬 보안 정책 → 계정 잠금 정책 → "계정 잠금 임계값"
해독 가능한 암호화 미사용    : 로컬 보안 정책 → 보안 옵션 → "해독 가능한 암호화를 사용하여 암호 저장" 사용 안 함
익명 열거 차단              : 로컬 보안 정책 → 보안 옵션 → "SAM 계정과 공유의 익명 열거 허용 안 함"
기본 공유 제거              : 시작 → 프로그램 → 관리도구 → 컴퓨터 관리 → 공유 폴더 → 공유에서 admin$·C$·D$·IPC$ 등 확인 후 제거(`net share`로 병행 확인)
```

PC(Windows) — 단말 행위 통제:

```text
화면보호기        : 시작 → 제어판 → 개인 설정 → 화면보호기(대기시간 + 재시작 시 암호 보호)
이동식 미디어     : 시작 → 설정 → Bluetooth 및 장치 → 자동실행 → "모든 미디어 및 장치에 자동 실행 사용" 해제
공유 폴더 제거    : 불필요 공유 해제, OS 침입차단(방화벽) 활성화 확인
```

## Reference Tables

**제품별 항목 수와 점검 그룹(2.5~2.9)**

| 제품 | 항목 수 | 점검 그룹 | 대표 항목 |
|---|---|---|---|
| Server(Linux) | 36 | 가. 계정 관리(5) / 나. 파일·디렉터리(14) / 다. 서비스 관리(15) / 라. 패치·로그(2) | root 원격 제한, 복잡도·잠금(5회 이하), passwd·shadow·cron 권한, SUID/SGID, world writable, r계열·FTP·NFS·NIS, Zone Transfer |
| Server(Windows) | 32 | 가. 계정 관리(8) / 나. 서비스 관리(10) / 다. 패치·로그(5) / 라. 보안 관리(9) | Administrator 이름 변경, Guest, 잠금 임계값, 해독 가능 암호화, 기본 공유, NetBIOS·RDS, SAM 접근 통제, 화면보호기, Autologon |
| PC(Windows) | 11 | 가. 계정 관리(2) / 나. 파일 시스템(3) / 다. 패치 관리(2) / 라. 보안 관리(4) | 패스워드 주기·정책 일치, 공유 폴더, 메신저 금지, Hot Fix·서비스팩, 방화벽, 화면보호기, 이동식 미디어, 무선랜 |
| PC(Mac) | 15 | 가. 계정 관리(4) / 나. 파일 시스템(2) / 다. 패치 관리(1) / 라. 보안 관리(8) | 패스워드 정책, Guest·자동 로그인 비활성, 안전한 OS 버전, 방화벽, 화면보호기, 관리자 암호 요구, 앱 보안, 백신·실시간 감시, 원격 기능 |
| PC(Linux) | 12 | 가. 계정 관리(4) / 나. 파일 시스템(2) / 다. 패치 관리(1) / 라. 보안 관리(5) | root 원격 금지, 패스워드 주기, 자동 로그인 금지, 계정·패스워드 파일 권한, 방화벽, 화면보호기, 무선랜, 이동식 미디어 |

**핵심 임계치 요약**

| 항목 | 기준 |
|---|---|
| 패스워드 복잡도 | 3종(대/소/숫/특) 8자리 이상 또는 2종 10자리 이상 |
| 계정 잠금 임계값 | 로그인 실패 **5회 이하** |
| `/etc/shadow` 권한 | root 소유 + **`400(-r--------)` 이하** (`/etc/passwd`·`/etc/group`·`/etc/hosts`는 `644` 이하) |
| world writable | 미존재가 양호 |
| 화면보호기 | 대기시간 설정 + 재시작 시 암호 보호 |

## Worked Example

**상황**: Linux 서버 20대를 운영하는 IaaS 사업자가 2.5 점검에서 "패스워드 복잡도"와 "계정 잠금 임계값" 두 항목이 모두 취약으로 나왔다.

1. **진단**: RedHat 계열은 `cat /etc/pam.d/system-auth | grep -v "^#"`, Debian 계열은 `cat /etc/security/pwquality.conf | grep -v "^#"`로 복잡도 설정을 확인했더니 `minlen`이 6이고 종류 제한이 없었다. 잠금은 `/etc/pam.d/common-auth`에 `deny` 설정이 없어 무제한이었다.
2. **조치**: 복잡도를 **3종 8자리(또는 2종 10자리)** 로 올리고, `pam_faillock`으로 임계값을 **5회 이하**로 설정한다. 두 항목은 파일을 손으로 고치기보다 `pam_faillock`·배포판 정책 모듈로 일괄 적용하는 편이 재현성이 높다.
3. **증적**: 두 항목 각각 설정 파일 원문, 적용 후 재로그인 실패 테스트(5회 실패 시 잠금) 결과, 20대 일괄 적용 스크립트와 실행 로그를 남긴다. 설정 파일 캡처만 제출하면 "적용 여부"를 증명하지 못한다.

## Key Takeaways

1. 서버·단말 OS CCE는 **계정·권한·서비스·패치·행위** 5계층으로 묶어 점검하면 누락이 줄어든다.
2. 복잡도(3종 8자리/2종 10자리)와 잠금 임계값(5회 이하)은 반드시 한 세트로 설정한다.
3. 파일 권한은 "진단 통과"가 아니라 **최소 권한**이 기준이다. `/etc/shadow`는 400, world writable은 0건이 목표다.
4. 레거시 서비스(r계열·FTP·NFS·NIS·NetBIOS·RDS)는 "안 쓰면 끈다"가 기본이며, 사용 시 접근통제를 증빙한다.
5. 서버에 단말 점검표를, 단말에 서버 점검표를 적용하면 증적 공백이 생긴다. 대상 성격이 축을 정한다.
6. 106개 항목 중 서버 68개, 단말 38개다. 두 영역을 함께 제출해야 CCE 점검이 완결된다.

## Connects To

- **Ch 11 (접근통제)**: 10.1~10.3 통제가 OS 계정·패스워드·특수권한 항목과 직접 대응한다.
- **Ch 13 (데이터 보호 및 암호화)**: 패스워드 해시·저장 암호화 항목이 암호 정책과 연결된다.
- **Ch 04 (자산·위험관리)**: 연 1회 CCE/CVE 점검 의무(3.3.2)의 실행 증적이 이 장이다.
- **Ch 16 (하이퍼바이저 CCE)**: 호스트 계층 점검에서 게스트 OS 점검으로 이어지는 하위 계층.
- **Ch 18~23 (응용·미들웨어·플랫폼 CCE)**: OS 위에서 동작하는 DB·WAS·컨테이너 점검으로 확장된다.
