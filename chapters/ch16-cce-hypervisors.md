# Chapter 16: 클라우드 CCE 취약점 점검 — 하이퍼바이저 (KVM, XenServer, ESXi, Hyper-V)

## Core Idea

하이퍼바이저 CCE 점검의 본질은 **호스트 계층의 관리 평면(Management Plane)을 닫는 일**이다. VM 안을 아무리 강하게 하드닝해도 호스트에 퇴직자 계정이 남아 있거나, 관리 Shell·MOB·SNMP가 열려 있거나, 가상 스위치가 Promiscuous 모드를 허용하면 테넌트 경계는 무너진다. KISA 「클라우드 취약점 점검 가이드(2024.06)」는 2.1~2.4에서 KVM(6개), XenServer(33개), ESXi(24개), Hyper-V(10개) 총 **73개 점검 항목**을 정의한다. 제품마다 명령과 화면은 다르지만 부적합이 반복되는 지점은 같다. 기본 계정·root 원격 접근, 관리 인터페이스 상시 개방, 가상 네트워크 스푸핑 허용, 패치·로그 방치다.

## Frameworks Introduced

### 1. 하이퍼바이저 CCE 4계층 방어선 프레임워크
- **When to use**: CSAP 연 1회 정기 취약점 점검(3.3.2), 신규 하이퍼바이저 클러스터 프로비저닝, 골든 이미지·IaC(Ansible/Terraform/Kickstart) 베이스라인 수립 시 적용한다.
- **How**:
  1. **호스트 계정·권한 경계(Identity Boundary)**: 불필요·기본 계정(`lp`, `uucp`, `nuucp`, 테스트 계정)을 제거하고, 일반 계정의 root 권한과 `su` 사용을 제한하며, 패스워드 사용규칙(복잡도·최대 사용기간)과 `passwd`/`group`(644, root 소유)·`shadow` 권한을 닫는다. ESXi는 `root` 원격 SSH 접속 제한(`PermitRootLogin`)과 계정 잠금 임계값(`/etc/pam.d/system-auth-tally`)이 핵심이다.
  2. **관리 인터페이스 축소(Management Surface Reduction)**: KVM의 `libvirtd` 세션 타임아웃·IP 접근 제한, XenServer의 `xsconsole` 권한과 `Remote Shell` 접근 제어, ESXi의 `ESXi Shell` 3종(사용 제한·자동 종료·세션 타임아웃)·MOB 비활성화·FTP 비활성화·SNMP Community String 복잡성, Hyper-V의 WMI 원격 실행 제한·전용 관리자 계정이 여기에 속한다. 관리 평면은 "필요할 때만, 인가된 IP에서, 짧게"가 기본값이다.
  3. **가상 네트워크·테넌트 격리(Virtual Network Policy)**: KVM `Default Bridge` 제거, XenServer `Guest VM 네트워크 분리`, ESXi 가상스위치 3정책(MAC 주소 변경·Promiscuous·Forged Transmits 모두 거부), Hyper-V의 MAC 스푸핑 제한·DHCP 가드·라우터 알람 가드가 테넌트 간 스니핑과 스푸핑을 막는다.
  4. **패치·로그 위생(Patch & Audit)**: 하이퍼바이저 버전·커널·VIB 승인 레벨을 최신 벤더 권고에 맞추고, syslog·SU 로그·로깅 수준·로그 파일 권한·로그 전송 포트 차단을 한 세트로 설정한다. ESXi는 이미지 프로필/VIB 승인 레벨 확인까지 포함한다.
- **Why it works / Failure mode**: 계정만 정리하고 ESXi Shell을 열어 두면 셸 한 번으로 계정 정리가 무의미해진다. 반대로 관리 포트만 닫고 Default Bridge를 남기면 같은 호스트의 VM이 게스트 트래픽을 본다. 네 계층은 서로의 우회로이므로 함께 닫아야 한다.

### 2. Linux 기반(KVM·XenServer) vs 임베디드/상용(ESXi·Hyper-V) 차등 점검 프레임워크
- **When to use**: 이기종 하이퍼바이저가 섞인 클라우드에서 제품별 점검 스크립트와 증적 양식을 설계할 때 사용한다.
- **How**:
  1. **Linux 기반(KVM 6개, XenServer 33개)**: OS 하드닝 항목이 그대로 적용된다. `/etc/passwd`·`/etc/group`·`/etc/profile`·`crontab`·부팅스크립트·`xsconsole` 파일 권한, `UMASK`, `SUID/SGID`, `PATH` 환경변수, syslog 설정과 전송 포트 차단까지 파일 권한 중심으로 점검한다.
  2. **임베디드/상용(ESXi 24개, Hyper-V 10개)**: OS 파일 점검 대신 **제품 전용 관리 인터페이스**가 점검 대상이다. ESXi는 `esxcli`·`vClient` 기준의 Shell/SSH/SNMP/FTP/NTP/SSL·MOB·VIB 항목으로, Hyper-V는 `Hyper-V 관리자` GUI 기준의 경로·계정·스위치 확장 기능(WMI, MAC 스푸핑, DHCP 가드, 라우터 알람 가드)으로 구성된다.
- **Why it works / Failure mode**: ESXi에 `/etc/passwd` 권한 점검표를 그대로 들이대면 증적을 만들 수 없고, KVM에 "MOB 비활성화"를 요구하면 존재하지 않는 항목을 점검하게 된다. 호스트 OS 성격에 맞는 점검 축을 골라야 심사 증적이 남는다.

## Key Concepts

- **Default Bridge (KVM)**: `libvirtd` 설치 시 자동 생성되는 `virbr0` NAT 브리지. 게스트가 호스트와 같은 대역을 공유해 측면 이동 경로가 되므로 `virsh net-list`로 확인 후 `virsh net-destroy default`·`virsh net-autostart --disable default`로 제거한다.
- **ESXi Shell 3종 세트**: `ESXi Shell 사용 제한`(`/etc/init.d/ESXShell status`), `ESXi Shell 자동 종료`, `ESXi Shell 및 SSH 세션 타임아웃`(`/UserVars/ESXiShellTimeOut`, `/UserVars/ESXiShellInteractiveTimeOut`)을 함께 설정한다. 하나만 설정하면 유휴 세션이 무기한 남는다.
- **MOB(Managed Object Browser)**: `https://<host>/mob`으로 vSphere 객체를 브라우저에서 직접 조작하는 관리 인터페이스. 인증 없이 노출되면 호스트 구성 변경 경로가 되므로 비활성화한다.
- **VIB / 이미지 프로필 승인 레벨**: ESXi에 설치되는 소프트웨어 패키지(VIB)와 이미지 프로필의 승인 수준(`VMwareCertified`/`VMwareAccepted`/`PartnerSupported`/`CommunitySupported`)을 확인해 검증되지 않은 코드가 호스트에 올라가지 않게 한다.
- **Promiscuous / Forged Transmits / MAC 주소 변경 정책(ESXi)**: 가상스위치의 세 가지 보안 정책. 모두 "거부"가 기본이며, 허용 시 VM이 다른 VM 트래픽을 캡처하거나 MAC을 위조할 수 있다.
- **DHCP 가드 / 라우터 알람 가드(Hyper-V)**: 가상 스위치 확장 기능. 비인가 DHCP 서버와 라우터 광고를 차단해 게스트가 트래픽 경로를 탈취하는 것을 막는다.
- **xsconsole(XenServer)**: 콘솔 기반 관리 도구. 파일 권한이 느슨하면 일반 계정이 호스트 구성을 열람·변경할 수 있다.
- **syslog 전송 포트 차단(XenServer)**: 하이퍼바이저의 로그 전송 포트를 외부에 열어두면 로그 무결성과 망분리가 동시에 깨진다.

## Mental Models

- **"호스트는 데이터센터의 BIOS다"**: BIOS에 아무나 들어가면 서버 전체가 무의미해지듯, 하이퍼바이저 관리 평면에 인가되지 않은 접근이 있으면 게스트 하드닝은 장식이 된다. 관리 평면은 최소 인원·최소 시간·최소 경로로 제한한다.
- **"가상 스위치는 물리 스위치보다 위험하다"**: 물리 스위치는 케이블을 꽂아야 하지만, 가상 스위치는 콘솔 권한만 있으면 정책을 바꿀 수 있다. 정책 변경 자체를 감사 대상으로 본다.
- **"항목 수가 아니라 그룹이 증적 단위다"**: ESXi 24개 항목은 계정·보안관리·패치로그 3그룹으로, XenServer 33개는 5그룹으로 묶여 심사된다. 그룹 단위로 스크립트와 증적을 만들면 누락이 줄어든다.
- **"패치 항목은 '최신'이 아니라 '근거 있는 버전'"**: 운영상 최신 적용이 불가하면 알려진 취약점이 없는 버전임을 벤더 권고와 함께 증빙한다.

## Anti-patterns

- **ESXi Shell을 "점검용"이라며 상시 활성화**: 점검이 끝나면 반드시 비활성화하고 세션 타임아웃을 건다. 상시 활성은 24개 항목 중 3개를 동시에 부적합으로 만든다.
- **Default Bridge를 남긴 채 방화벽만 강화**: `virbr0`는 호스트 내부 통신이라 외부 방화벽 규칙과 무관하다. 브리지 자체를 제거한다.
- **Hyper-V MAC 스푸핑을 "레거시 VM 호환" 이유로 허용**: 필요한 VM에만 예외를 두고, 예외 목록과 사유를 증적으로 남긴다.
- **SNMP Community String을 `public`으로 유지**: ESXi·XenServer 모두 기본값 노출이 단골 지적 사항이다. 복잡성 설정과 IP 제한을 함께 건다.
- **패치 항목을 "서비스 영향"으로 매번 위험수용**: 법적·인증 의무 항목은 DoA로 넘길 수 없다. 벤더 권고 근거와 재점검 일정을 남긴다.

## Code Examples

KVM — 불필요한 로그인 가능 계정 확인과 IP 접근 제한:

```bash
# 로그인 가능한 계정 목록
grep /bin/bash /etc/passwd | cut -f1 -d:

# 방화벽 기본 정책과 예외 확인
iptables -L -n -v
iptables -t nat -L
iptables -P INPUT DROP
iptables -A INPUT -p tcp -s [접근 허용 IP] --dport [포트 번호] -j ACCEPT
service iptables save
```

KVM — Default Bridge 제거와 버전 확인(최신 패치 증적):

```bash
virsh net-list                      # 기본 네트워크 존재 확인
virsh net-destroy default
virsh net-autostart --disable default
libvirtd --version
virsh version
kvm --version
```

ESXi — Shell 3종 세트 점검:

```bash
/etc/init.d/ESXShell status
esxcli system settings advanced list -o "/UserVars/ESXiShellTimeOut"
esxcli system settings advanced set  -o "/UserVars/ESXiShellTimeOut" -i <초>
esxcli system settings advanced list -o "/UserVars/ESXiShellInteractiveTimeOut"
```

XenServer — 계정·파일 권한 기본 점검:

```bash
cat /etc/passwd | egrep "lp:|uucp:|nuucp:"   # 불필요 default 계정
userdel lp; userdel uucp; userdel nuucp
ls -al /etc/passwd && chmod 644 /etc/passwd && chown root /etc/passwd
ls -al /etc/group  && chmod 644 /etc/group  && chown root /etc/group
```

Hyper-V — GUI 기준 점검 경로(명령 아님):

```text
가상 OS의 MAC 스푸핑 제한 : Hyper-v 관리자 → 해당 가상 OS 설정 → 네트워크 어댑터 → 고급 기능 → "MAC 주소 스푸핑" 체크 해제(라우터 가드·DHCP 가드도 같은 화면)
가상 머신/가상 하드디스크 경로 : Hyper-v 관리자 → 해당 가상 OS 작업 → Hyper-v 설정 → 가상 컴퓨터(가상 하드 디스크는 같은 화면의 해당 항목)에서 기본 경로를 유추하기 어려운 경로로 변경
전용 관리자 계정 : Administrator 외 Hyper-V 관리자 전용 계정 사용, WMI 원격 실행 제한
```

## Reference Tables

**제품별 항목 수와 점검 그룹(2.1~2.4)**

| 제품 | 항목 수 | 점검 그룹 | 대표 항목 |
|---|---|---|---|
| KVM | 6 | 가. 보안 설정 | 불필요한 계정 제거, Session Timeout, IP 접근 제한, Default Bridge 제거, 로그 관리, 최신 보안 패치 |
| XenServer | 33 | 가. 계정 관리(7) / 나. 파일 시스템(12) / 다. 네트워크·응용(5) / 라. 하이퍼바이저 정책(3) / 마. 패치·로그(6) | Default 계정, SU 제한, UMASK, xsconsole·crontab·`/etc/profile` 권한, Remote Shell 접근 제어, Guest VM 네트워크 분리, syslog 전송 포트 차단 |
| ESXi | 24 | 가. 계정 관리(4) / 나. 보안 관리(18) / 다. 패치·로그(2) | root 원격 접속 제한, 패스워드·잠금 임계값, ESXi Shell 3종, 가상스위치 3정책, SNMP, FTP 4종, NTP, SSL 타임아웃, MOB, VIB |
| Hyper-V | 10 | 가. 파일 관리(3) / 나. 보안 설정(6) / 다. 패치 관리(1) | VM·VHD 기본 경로, 보안 관련 파일, 인가된 IP, 전용 관리자 계정, WMI 원격 실행 제한, MAC 스푸핑·DHCP 가드·라우터 알람 가드 |

**심사 단골 레드플래그**

| 신호 | 의미 | 조치 |
|---|---|---|
| `/etc/init.d/ESXShell status` → running | 관리 평면 상시 개방 | 비활성화 + 세션 타임아웃 |
| `virsh net-list` → default active | 테넌트 측면 이동 경로 | 브리지 제거·자동시작 해제 |
| SNMP community = `public` | 장비 정보 무인증 노출 | 복잡성 + 접근 IP 제한 |
| 가상스위치 Promiscuous 허용 | 테넌트 트래픽 캡처 가능 | 정책 거부로 변경 |
| 하이퍼바이저 버전이 벤더 권고 미달 | 패치 항목 부적합 | 근거 있는 버전으로 상향 |

## Worked Example

**상황**: IaaS 사업자가 ESXi 6.x 호스트 3대를 CSAP 심사에 제출한다. 점검표 24항목 중 "관리 평면" 3항목(ESXi Shell 사용 제한·자동 종료·세션 타임아웃)이 모두 미설정으로 나왔다.

1. **진단**: `vClient 실행 → ESXi 호스트 → 관리 → 서비스`에서 `TSM`·`TSM-SSH`가 `실행 중`, `UserVars.ESXiShellTimeOut`이 `0`(무제한), `UserVars.ESXiShellInteractiveTimeOut`도 `0`으로 확인된다.
2. **조치**: `TSM`·`TSM-SSH`를 중지·자동 시작 안 함으로 변경하고, `esxcli system settings advanced set -o "/UserVars/ESXiShellTimeOut" -i 600`, `.../ESXiShellInteractiveTimeOut -i 300`으로 설정한 뒤 적용을 위해 호스트를 재부팅하거나 즉시 적용한다.
3. **증적**: 세 항목 각각의 변경 전/후 화면과 `esxcli ... list` 출력을 캡처하고, 재부팅 후에도 값이 유지되는지 재확인한 로그를 함께 남긴다. 값 변경만 하고 재부팅 후 재확인을 빠뜨리면 "설정했으나 미적용"으로 판정된다.

## Key Takeaways

1. 하이퍼바이저 점검은 **관리 평면(계정·Shell·MOB·SNMP·FTP·WMI)** 을 닫는 일이 절반이다.
2. 가상 네트워크 정책(브리지 제거, 스위치 3정책, MAC 스푸핑·DHCP 가드)은 테넌트 격리의 마지막 방어선이다.
3. Linux 기반(KVM·XenServer)은 파일 권한·PAM 중심, 임베디드(ESXi·Hyper-V)는 제품 전용 인터페이스 중심으로 점검 축이 다르다.
4. ESXi Shell은 3항목이 한 세트다. 하나만 설정하면 나머지 두 항목이 부적합으로 남는다.
5. 패치 항목은 "최신"이 아니라 **벤더 권고 대비 근거 있는 버전**으로 증빙한다.
6. 179개 항목 중 73개가 하이퍼바이저 구간이다. 이 구간을 비워두면 CCE 점검의 40%가 증적 없이 남는다.

## Connects To

- **Ch 10 (가상화 보안)**: 9.1 가상자원 회수·하이퍼바이저 연관성 분석의 CCE 실행 레이어.
- **Ch 11 (접근통제)**: 호스트 계정·특수권한·MFA 통제가 하이퍼바이저 계정 항목과 직접 대응한다.
- **Ch 12 (네트워크 보안)**: 5대 망분리·긴급 원격운영 예외가 관리 인터페이스 접근 제어와 맞물린다.
- **Ch 17 (서버·PC OS CCE)**: 게스트 OS 점검으로 이어지는 상위 계층.
- **Ch 21 (컨테이너·Kubernetes CCE)**: 하이퍼바이저 위에서 다시 가상화되는 계층.
