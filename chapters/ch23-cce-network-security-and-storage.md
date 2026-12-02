# Chapter 23: 클라우드 CCE 취약점 점검 — 네트워크·정보보호시스템·스토리지 장비

## Core Idea
클라우드 가상화 계층 아래를 지탱하는 물리·어플라이언스 장비(네트워크 장비, 정보보호시스템, 스토리지)는 한 번 침해되면 망분리와 멀티테넌트 격리가 통째로 무너진다. KISA 클라우드 취약점 점검 가이드(2024.06)의 3개 장비 영역(총 31개 CCE 항목)은 **초기 계정·패스워드 제거와 강력한 해시 저장(SHA-256), 호스트(`/32`) 단위 원격 관리 ACL과 10분(600초) 세션 타임아웃, SNMP·TFTP·미사용 포트 등 불필요 기능 차단 및 All Deny 정책 관리**를 핵심 합격선으로 요구한다.

## Frameworks Introduced

### 1. 네트워크 장비(Cisco IOS / Juniper Junos) 4대 하드닝 체계 (12개 항목)
- **When to use**: 클라우드 백본·L2/L3 스위치·라우터의 정기 CCE 취약점 점검(CSAP 3.3.2)과 신규 네트워크 장비 인수 시 적용한다.
- **How**:
  1. **계정·암호화 저장 (3개)**: 출고 초기 패스워드를 교체하고 Console·VTY·`enable` 패스워드를 서로 다르게 설정한다. 대·소문자·숫자·특수문자 중 3종 조합 **8자리 이상**(계정명 3자 이상 연속 금지)을 적용하며, 단순 평문·취약한 Vigenere 암호화 대신 **SHA-256(Cisco Type 8 `enable algorithm-type sha256`, Juniper `password format sha2`)**로 저장한다.
  2. **VTY 접근통제 및 타임아웃 (2개)**: VTY 원격 접속 ACL(Cisco `access-class`, Juniper `lo0` input filter)을 **반드시 호스트(`/32`) 단위**로 제한한다(대역 단위 허용은 취약; 장비 미지원 시 앞단 방화벽 통제로 양호 인정). Console과 VTY 모두 **Session Timeout 600초(10분) 이하**를 적용한다(`exec-timeout 0 0` 금지).
  3. **패치 및 불필요 서비스·포트 차단 (7개)**: `show version`으로 벤더 권장 버전(Cisco GD 단계 IOS 등)을 유지한다. 미사용 SNMP는 비활성화하고, NMS 연동 시에는 기본 문자열(`public`/`private`) 제거 + **RO(Read-Only)** 권한 + **SNMP ACL**을 3종 세트로 묶는다. 비인증 파일 전송 프로토콜인 **TFTP**를 차단하고, 미사용 물리 인터페이스는 `shutdown`(Juniper `disable`) 처리한다.
- **Why it works / Failure mode**: VTY ACL을 `/24` 관리망 대역으로 열어 두거나 `service password-encryption`만 켜고 `enable secret`을 SHA-256으로 올리지 않으면 심사에서 곧바로 취약 판정을 받는다.

### 2. 정보보호시스템(방화벽·IPS·IDS·VPN) 운영·정책 수명주기 통제 (14개 항목)
- **When to use**: 클라우드 경계·내부망에 배치된 방화벽, IPS, IDS, VPN 등 어플라이언스·소프트웨어형 정보보호시스템을 점검할 때 쓴다.
- **How**:
  1. **계정·역할 분리 (4개)**: 출고 기본 계정명·패스워드를 변경하고(ID 변경 불가 장비는 패스워드로 보완), 2종 조합 10자리+ 또는 3종 조합 8자리+ 복잡도(미지원 시 최대 사용기간 설정)를 적용한다. 관리자·운영자·관제 등 **역할별 최소 권한**을 분리하고, 1인 1계정 원칙에 따라 공용·휴면 계정을 삭제한다.
  2. **호스트 단위 암호화 관리접속 (3개)**: 원격 관리 접속은 **IP 단위(`/32`)**로만 허용하며(IP 대역 설정 취약), **HTTPS·SSH** 암호화 채널만 열고 **Telnet**을 차단한다. 유휴 세션 타임아웃은 **10분 이내**로 고정한다.
  3. **패치·정책 표준화·이상징후·SNMP 통제 (7개)**: 패치 정책 수립과 자동 업데이트(또는 정기점검+긴급 패치)를 유지한다. 방화벽은 기본 **All Deny**(IP/서비스 `ANY` 금지; 패턴 기반 장비는 N/A)를 지키고, 표준 객체명 규약·카테고리 정렬(고빈도 공개 서비스군 최상단 배치)·주기적 미사용 정책 제거(패턴 장비는 패턴 업데이트)를 수행한다. 이상징후 경고(이메일/SMS)와 Web Dashboard 장비 사용량 정기 검토를 운영하며(24시간 관제 시 양호), 불필요 SNMP 중지 및 기본 문자열 제거(**SNMPv3** 권고)를 적용한다. 소프트웨어형 보안장비는 기반 OS 취약점 점검까지 병행 확인한다.

### 3. 스토리지 장비 계정 보호 5대 기준 (5개 항목)
- **When to use**: 클라우드 블록·파일 스토리지(SAN/NAS) 장비의 관리 계정 체계를 점검할 때 적용한다. 벤더별 CLI/UI가 상이하므로 설정 화면 확인과 담당자 인터뷰를 병행한다.
- **How**:
  1. **`root` 원격 직접 접속 차단**: 일반 개인 계정으로 접속 후 권한 상승(`su`/`sudo`)하게 강제해 작업자 책임추적성을 확보한다.
  2. **패스워드·잠금·수명주기 3대 임계치**: `root`와 일반 계정 모두 **3종 조합 8자리 이상 또는 2종 조합 10자리 이상**, 로그인 실패 **5회 이하 계정 잠금**, 패스워드 최대 사용기간 **90일 이내**를 적용한다.
  3. **불필요 계정 정리**: 제조사 디폴트 계정, 구축 시 만든 테스트 계정, 퇴직자·의심 계정을 주기적으로 전수 삭제한다.

## Key Concepts
- **Cisco Type 8 (SHA-256) vs `service password-encryption`**: `service password-encryption`(Type 7)은 구조가 단순한 Vigenere 알고리즘이라 쉽게 복호화된다. IOS 15.3(3)M 이상에서는 `enable algorithm-type sha256`을, Juniper에서는 `password format sha2`를 적용해야 안전하다.
- **Host(`/32`) 단위 관리 ACL**: 네트워크 장비 VTY와 정보보호시스템 원격 관리 접근통제 모두 서브넷 대역(`/24`) 허용을 **취약**으로 판정하며, 지정 관리자 단말 IP(`/32`)만 허용해야 양호하다.
- **`exec-timeout 0 0` 함정**: Cisco VTY/Console에서 `0 0`은 타임아웃 무제한을 뜻한다. 반드시 `exec-timeout 5 0`~`10 0`(600초 이하)으로 설정해야 한다.
- **SNMP 4중 통제 (비활성화 → 문자열 복잡성 → ACL → RO 권한)**: 모니터링에 SNMP가 필수라면 `public`/`private` 제거, **Read-Only(RO)** 고정, 허용 NMS IP ACL 지정, 가급적 암호화·해시를 지원하는 **SNMPv3** 사용까지 묶어야 한다.
- **TFTP (Trivial File Transfer Protocol)**: 인증 절차 없이 파일을 읽고 쓸 수 있는 UDP 프로토콜. 네트워크 장비에서 켜 두면 설정 파일 유출 통로가 된다.
- **방화벽 All Deny & 표준 객체명·상단 배치**: 기본 차단 원칙 아래 허용 IP·포트만 명시(`ANY` 금지)하고, IP 숫자 오타를 막기 위해 표준 객체명을 쓰며, 트래픽이 많은 공개 서비스군을 정책 최상단에 배치해 장비 성능과 가독성을 함께 확보한다.
- **SW형 정보보호시스템 자체 OS 점검**: 전용 어플라이언스가 아니라 범용 Linux/Windows 위에 올린 보안 솔루션이라면 보안장비 CCE 14개와 별도로 기반 OS 취약점 점검 증적이 필요하다.

## Mental Models
- **관리 경로는 무조건 `/32` + 암호화 + 10분 타임아웃 3종 세트로 묶어라**: 네트워크 장비(VTY), 정보보호시스템(Web/SSH), 스토리지(관리 콘솔) 모두 관리 계정이 뚫리면 전체 테넌트가 위험해진다. 대역 허용(`/24`), Telnet, 무제한 세션 중 하나라도 남으면 즉시 결함이다.
- **SNMP를 켜야 한다면 'N/A'가 아니라 3개 연계 항목이 연쇄 발동한다**: 트래픽 모니터링 때문에 SNMP 서비스 활성화 항목을 N/A(또는 양호)로 넘겼다면, 뒤따르는 Community String 복잡성·SNMP ACL·RO 권한 3개 항목을 빠짐없이 충족해야 최종 양호가 된다.
- **장비 보안은 '설정값'과 '운영 증적'이 반반이다**: 네트워크 장비는 `show running-config`로 대부분 판정되지만, 정보보호시스템의 정책 정리·장비 사용량 검토·패치 정책과 스토리지 5개 항목은 인터뷰·대시보드 캡처·정기점검 보고서 같은 운영 증적이 함께 갖춰져야 심사를 통과한다.

## Anti-patterns
- **관리망 대역(`/24`) 전체를 VTY·방화벽 관리자 IP로 등록**: "내부 관리망이니까 안전하다"며 대역으로 열어 두면 KISA CCE 기준(호스트 단위 제한)에 정면 위배된다.
- **SNMP RW(Read-Write) 권한 또는 `public`/`private` 문자열 방치**: 네트워크 구성·MAC·라우팅 테이블 노출뿐 아니라 원격 설정 변조까지 허용하는 치명적 결함이다.
- **방화벽 정책에 임시 `ANY` 규칙 방치 및 담당자별 임의 네이밍**: 장애 대응 중 열어 둔 `ANY` 규칙이나 퇴직자 관련 미사용 규칙이 정리되지 않으면 11.1.3과 정보보호시스템 CCE에서 동시 지적받는다.
- **스토리지 `root` 원격 SSH 허용 및 패스워드 만료기간 미설정**: 구축 벤더 엔지니어가 `root`로 원격 접속하던 관행을 그대로 두면 작업자 식별이 불가능하고 90일 변경 주기 기준도 깨진다.
- **미사용 스위치 포트 `no shutdown` 상태 방치**: 전산실 물리 포트에 비인가 장비가 연결되었을 때 즉각 내부망 접근 경로가 열릴 수 있다.

## Code Examples

### 1. Cisco IOS 네트워크 장비 진단 및 하드닝
```cisco
! [진단] 설정·버전·SNMP·인터페이스 상태 확인
show running-config
show version
show snmp
show ip interface brief

! [조치] SHA-256 암호화 패스워드, 호스트(/32) VTY ACL, 5분 타임아웃
configure terminal
service password-encryption
enable algorithm-type sha256 secret Str0ng#Adm1n!24
access-list 10 permit host 10.10.10.50
access-list 10 deny any
line console 0
 login
 exec-timeout 5 0
line vty 0 4
 login
 transport input ssh
 access-class 10 in
 exec-timeout 5 0

! [조치] SNMP 통제(미사용 시 no snmp-server), TFTP 차단, 미사용 포트 shutdown
access-list 20 permit host 10.10.10.60
snmp-server community K9#mN2!vQ8 RO 20
no tftp-server
interface FastEthernet0/1
 shutdown
end
```

### 2. Juniper Junos 네트워크 장비 진단 및 하드닝
```junos
# [진단]
show configuration
show version
show cli

# [조치] SHA-2 패스워드, 5분 idle-timeout, lo0 호스트(/32) 필터
set system login password format sha2
set system login class sec-admin idle-timeout 5
set system login class sec-admin permissions all
set system login user netops class sec-admin

set firewall family inet filter vty-protect term allow-mgmt from address 10.10.10.50/32
set firewall family inet filter vty-protect term allow-mgmt from protocol tcp
set firewall family inet filter vty-protect term allow-mgmt from port ssh
set firewall family inet filter vty-protect term allow-mgmt then accept
set firewall family inet filter vty-protect term deny-mgmt from protocol tcp
set firewall family inet filter vty-protect term deny-mgmt from port [ ssh telnet ]
set firewall family inet filter vty-protect term deny-mgmt then log
set firewall family inet filter vty-protect term deny-mgmt then reject
set firewall family inet filter vty-protect term default-allow then accept
set interfaces lo0 unit 0 family inet filter input vty-protect

# [조치] SNMP RO + 호스트 제한(미사용 시 delete snmp), TFTP 차단, 포트 비활성화
set policy-options prefix-list nms-hosts 10.10.10.60/32
set snmp community K9#mN2!vQ8 authorization read-only
set snmp community K9#mN2!vQ8 client-list-name nms-hosts
delete system services tftp-server
set interfaces ge-0/0/1 disable
commit
```

## Reference Tables

| 대상 장비 | 총 항목 | 영역별 항목 수 | 핵심 양호(Pass) 기준 및 임계치 | 주요 점검 방법 |
| :--- | :---: | :--- | :--- | :--- |
| **Network Device** (2.35) | **12** | 계정 3 / 접근 2 / 패치 1 / 기능 6 | 초기 패스워드 변경, 3종 조합 **8자+**(계정명 3자 연속 금지), **SHA-256** 암호화 저장(Type 8/`sha2`), VTY ACL **Host(`/32`)** 단위, Session Timeout **≤ 600초**, 최신 패치(GD), SNMP 미사용 차단 또는 복잡 문자열 + **ACL** + **RO**, **TFTP** 차단, 미사용 포트 `shutdown` | Cisco `show run`/`show version`/`show snmp`/`show ip int brief`, Juniper `show config`/`show cli` |
| **정보보호시스템** (2.36) | **14** | 계정 4 / 접근 3 / 패치 1 / 기능 6 | Default ID·PW 변경, 2종 10자+ / 3종 8자+ 복잡도, 역할별 권한 분리, 1인 1계정·공용/휴면 제거, 원격관리 **IP(`/32`)** 제한, **HTTPS/SSH** 전용(Telnet 금지), Timeout **≤ 10분**, 패치 정책·자동 업데이트, **All Deny**(`ANY` 금지)·표준 객체명·주기적 정책 정리, 이상징후 경고·사용량 검토(24h 관제 양호), SNMP 중지 또는 복잡 문자열(**v3** 권고) | 관리 Web UI·SSH 확인, 담당자 인터뷰, 24시간 관제·정기점검 보고서, SW형은 OS 점검 병행 |
| **스토리지** (2.37) | **5** | 계정 관리 5 | **`root` 원격 접속 제한**, 패스워드 복잡도(**3종 8자+ / 2종 10자+**), 계정 잠금 임계값 **≤ 5회**, 패스워드 최대 사용기간 **≤ 90일**, 디폴트·테스트·퇴직자·의심 계정 제거 | 장비 관리 콘솔·CLI 확인 및 담당자 인터뷰 병행 |

## Worked Example
**시나리오: 공공 클라우드 경계 스위치·방화벽·SAN 스토리지 통합 CCE 점검**
1. **네트워크 장비(L3 스위치) 점검 및 조치**: `show running-config`를 확인한 결과 VTY ACL이 관리망 대역(`10.10.10.0/24`)으로 열려 있고 `exec-timeout 0 0`과 `snmp-server community public RW`가 남아 있었다. 즉시 관리자 배스천 호스트 IP(`10.10.10.50/32`)만 허용하는 ACL로 좁히고, `exec-timeout 5 0`과 `enable algorithm-type sha256`을 적용한다. SNMP는 NMS 서버 IP(`10.10.10.60/32`) ACL을 붙여 복잡 문자열 + **RO**로 전환하고, `show ip interface brief`에서 미사용 포트 12개를 `shutdown` 처리한다.
2. **정보보호시스템(경계 방화벽·IPS) 정비**: 방화벽 관리 계정에 남아 있던 공용 `sec_team` 계정을 삭제하고 관리자·운영자·관제 3개 역할로 개인 계정을 분리한다. 관리자 Web UI 접속 허용 IP를 대역에서 지정 단말 `/32` 목록으로 바꾸고 Telnet을 끈 뒤 세션 타임아웃을 10분으로 맞춘다. 분기 룰셋 검토를 돌려 기간 만료 규칙과 `ANY` 임시 규칙을 제거하고, 표준 객체명 규약에 맞춰 공개 서비스군 규칙을 상단으로 정렬한다. 24시간 보안관제 위탁 월간 보고서와 IPS 패턴 자동 업데이트 이력을 증적으로 묶는다.
3. **SAN 스토리지 계정 하드닝**: 스토리지 관리 콘솔에서 `root` 원격 SSH 접속을 차단하고 개인 관리자 계정을 발급한다. 패스워드 정책을 3종 8자리 이상, 실패 **5회 잠금**, 최대 사용기간 **90일**로 설정하고 구축 당시 남아 있던 `test_vendor` 계정을 삭제한 뒤 설정 화면을 캡처해 CSAP 3.3.2·11.1.3 증적으로 제출한다.

## Key Takeaways
- 네트워크 장비와 정보보호시스템의 원격 관리 ACL은 **서브넷 대역(`/24`)이 아닌 반드시 호스트(`/32`) 단위**로 제한해야 하며, 세션 타임아웃은 모두 **10분(600초) 이하**가 합격선이다.
- Cisco `service password-encryption`만으로는 부족하다. **SHA-256(Cisco Type 8, Juniper `sha2`)** 적용 여부와 `exec-timeout 0 0` 잔존 여부를 반드시 확인하라.
- SNMP를 모니터링에 쓸 때는 **복잡한 Community String + NMS 호스트 ACL + RO(Read-Only) 권한** 3가지를 묶어 적용하고, 정보보호시스템은 암호화를 지원하는 **SNMPv3**로 전환하는 것이 안전하다.
- 정보보호시스템은 **All Deny 원칙(`ANY` 금지), 표준 객체명, 주기적 미사용 정책 제거, 24시간 관제(또는 이메일/SMS 경고·사용량 검토)**를 운영 증적과 함께 갖춰야 하며, SW형 장비는 기반 OS 취약점 점검까지 포함해야 한다.
- 스토리지 장비는 **`root` 원격 차단, 5회 잠금, 90일 최대 사용기간, 3종 8자+/2종 10자+ 복잡도, 불필요 계정 제거** 5개 계정 통제가 핵심이다.

## Connects To
- **[ch04 (3. 자산관리 — 3.3.2 취약점 점검)](ch04-asset-and-risk-management.md)**: 네트워크·정보보호·스토리지 장비 전수 자산 등록과 연 1회 CCE 점검·보완조치 절차의 직접 대상이다.
- **[ch11 (10. 접근통제)](ch11-access-control.md)**: 1인 1계정, 공용/휴면 계정 금지, 5회 잠금, 90일 변경, 패스워드 복잡도 기준이 정보보호시스템·스토리지 CCE 항목과 1:1로 연결된다.
- **[ch12 (11. 네트워크 보안)](ch12-network-security.md)**: 11.1.1 지정 단말 통제, 11.1.3 정보보호시스템 룰셋 정기 검토·관제 위탁, 11.1.4 암호화 통신(HTTPS/SSH)의 기술적 구현 지침이다.
- **[ch13 (12. 데이터 보호 및 암호화)](ch13-data-protection-and-encryption.md)**: 12.2 저장매체 보호 및 데이터 격리 기반이 되는 스토리지 장비의 관리자 접근통제를 보강한다.
- **[ch15 (14. 국가기관등의 보안요구사항 — 14.1.2/14.3.1)](ch15-public-sector-requirements.md)**: 공공 클라우드 정보보호시스템은 본 장의 CCE 하드닝과 함께 CC인증/보안기능확인서·KCMVP 검증필 암호모듈 유효기간 관리가 병행되어야 한다.
