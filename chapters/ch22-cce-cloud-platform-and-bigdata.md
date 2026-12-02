# Chapter 22: 클라우드 CCE 취약점 점검 — 클라우드 플랫폼·분산스토리지·빅데이터·PaaS (OpenStack, Ceph, Hadoop, BOSH)

## Core Idea
클라우드 인프라를 떠받치는 IaaS 플랫폼(OpenStack), 분산 스토리지(Ceph), 빅데이터 클러스터(Hadoop), PaaS 오케스트레이션(BOSH Director·UAA)은 공통적으로 컴포넌트 간 내부 API 호출과 키·설정 파일이 평문이나 과도한 권한으로 방치될 때 연쇄 침해가 일어난다. KISA 클라우드 취약점 점검 가이드(2024.06)의 5개 기술 영역(총 74개 CCE 항목)은 **설정·키 파일 최소 권한(`640`/`400`), 서비스 간 상호 TLS·Kerberos·CephX 인증 강제, 기본값 함정(`admin_token`, `noauth`, `WebHDFS`, `idle-timeout: 1800`) 제거**라는 세 축으로 점검 기준을 묶는다.

## Frameworks Introduced

### 1. OpenStack 3계층 보안 강화 프레임워크 (47개 항목)
- **When to use**: OpenStack 기반 프라이빗·공공 IaaS 클라우드의 컨트롤러·컴퓨트·스토리지 노드를 정기 CCE 점검하거나 신규 배포 후 하드닝할 때 쓴다.
- **How**:
  1. **파일 소유권·권한 일괄 잠금 (14개)**: 7개 핵심 컴포넌트(Keystone, Horizon, Nova, Cinder, Glance, Manila, Neutron) 설정파일에 **`640` 이하** 권한을 적용한다. 소유자/그룹은 Keystone만 `keystone:keystone`이고 나머지 6개는 `root:<서비스그룹>`으로 구분한다.
  2. **내부 제어면 TLS 및 토큰 해시 강화 (15개)**: Keystone HTTP 443 TLS와 PKI 토큰 `hash_algorithm = sha256`(기본 `md5` 교체)을 적용하고, 모든 서비스 간 `[keystone_authtoken]` 및 상호 API 호출(`Nova↔Glance`, `Cinder↔Nova/Glance`, `Manila↔Nova/Neutron/Cinder`)에서 `https://` 엔드포인트와 `insecure = False`를 강제한다. Neutron API는 `use_ssl = True`, Horizon 프록시 뒤는 `SECURE_PROXY_SSL_HEADER`를 활성화한다.
  3. **인증·웹·DoS·볼륨 암호화 하드닝 (18개)**: 부트스트랩용 `admin_token`과 `AdminTokenAuthMiddleware`를 제거하고, Nova·Cinder·Glance·Manila의 `auth_strategy`를 `keystone`으로 고정한다. Keystone·Cinder·Manila에 `max_request_body_size = 114688`을 설정해 대용량 요청 DoS를 막고, Horizon 8종 쿠키·패스워드 옵션과 Cinder NAS 안전 모드(`auto`), Barbican 기반 볼륨 암호화(`KEY_MANAGER`)를 적용한다.
- **Why it works / Failure mode**: Cinder의 `auth_strategy` 기본값이 `noauth`이고, Horizon의 `DISABLE_PASSWORD_REVEAL`·`ENFORCE_PASSWORD_CHECK` 기본값이 `False`라서 설치 직후 점검하면 대량 취약 판정을 받는다.

### 2. 분산 스토리지(Ceph)·빅데이터(Hadoop) 클러스터 무결성 체계 (16개 항목)
- **When to use**: OpenStack 백엔드 Ceph 클러스터나 공공·민간 데이터 분석용 Hadoop(HDFS/YARN) 클러스터를 CSAP 3.3.2 취약점 점검 대상에 포함할 때 적용한다.
- **How**:
  1. **Ceph 3중 방어 (7개)**: `/etc/ceph/*.keyring`은 소유자 `root`/관리자·권한 **`400`**, 배포용 `~/.ssh`는 `700`·키 파일은 `600`, `ceph.conf`는 Other 쓰기 제거(`o-w`)로 잠근다. `[global]`에 **CEPHX** 인증을 켜고, `root`나 데몬 전용 `ceph` 계정이 아닌 별도 관리자 계정(`sudoers`)을 분리하며, 호스트 **SELinux**를 활성화하고 `ceph -v`로 패치를 유지한다.
  2. **Hadoop Kerberos + 전송 암호화 + ACL (9개)**: 로컬 데이터 디렉터리(`name`/`data`/`journalnode`)는 `hdfs:hadoop` `700`, HDFS `/`·`/user`는 `755`, Kerberos `.keytab` 파일은 각 서비스 소유자(`hdfs`/`yarn`/`mapred`)·권한 **`400` 이하**로 제한한다. `core-site.xml`에서 Kerberos 인증과 SASL RPC 암호화(`privacy`)를 켜고, `hdfs-site.xml`에서 미사용 **WebHDFS**(기본 `true`, 포트 `50070`/`50075`)를 끄며 DTP 데이터 전송 암호화를 활성화한다. `hadoop-policy.xml`의 ACL에서 `*`(전체 허용)를 제거하고 4개 핵심 XML의 로그 경로 기록과 `hadoop version` 패치를 확인한다.
- **Why it works / Failure mode**: Hadoop은 `hadoop-policy.xml`을 비워 두면 기본값이 전체 허용(`*`)이고 WebHDFS도 기본 활성 상태라, Kerberos만 켜고 세부 XML을 놓치면 비인가 블록 열람 경로가 그대로 남는다.

### 3. PaaS 오케스트레이션(BOSH Director·UAA) 인증·감사 통합 모델 (11개 항목)
- **When to use**: Cloud Foundry·PaaS-TA 기반 클라우드 플랫폼에서 BOSH Director와 UAA(User Account and Authentication) 서버를 운영·심사할 때 적용한다.
- **How**:
  1. **Director 계정 위임 및 감사 로깅 (5개)**: 기본 `admin` 자격증명 의존을 없애고 사용자 관리를 UAA에 위임한다. `uaac users`로 `bosh.admin`·`bosh.read`·`bosh.stemcells.upload`·`bosh.releases.upload` 권한을 점검해 과잉 권한과 미사용 계정을 삭제한다. Director↔UAA 구간에 SSL 인증서를 구성하고, 기본 `false`인 이벤트 로그(`director.events.record_events`)와 API 접근 로그(`director.log_access_events`)를 켠다.
  2. **UAA 로그인·세션·로깅 임계치 강제 (6개)**: `uaa.yml`에서 계정 잠금 임계값 **5회 이하**, 패스워드 복잡도(3종 조합 8자리+ 또는 2종 조합 10자리+), 세션 유휴 타임아웃 **600초(10분) 이하**(기본 `1800`초), `login.protocol: https`, 로깅 레벨 **INFO 이상**을 설정하고 `bosh env` 및 매니페스트 버전으로 최신 패치를 관리한다.

## Key Concepts
- **`keystone:keystone` vs `root:<service>` 소유권 규칙**: OpenStack 7개 컴포넌트 중 Identity(Keystone) 설정파일만 `keystone:keystone` 소유이고, Horizon·Nova·Cinder·Glance·Manila·Neutron은 모두 `root:<서비스그룹>` + `640` 이하를 요구한다.
- **`admin_token` & `AdminTokenAuthMiddleware`**: Keystone 초기 부트스트랩용 고정 관리자 토큰. 배포 완료 후 `keystone.conf`와 `keystone-paste.ini` 양쪽에서 모두 비활성화하지 않으면 인증을 우회해 클라우드 전체 관리자 권한을 탈취당한다.
- **`BarbicanKeyManager`**: OpenStack Cinder·Nova `[KEY_MANAGER]` `api_class`에 지정하는 KMS 연동 드라이버. 기본값인 `ConfKeyManager` 대신 Barbican을 연결해야 블록 볼륨 저장 암호화가 안전하게 동작한다.
- **`max_request_body_size` (114688 bytes)**: Keystone·Cinder·Manila API에서 단일 요청 본문 크기를 112KB로 제한해 대용량 페이로드 기반 DoS 공격을 차단하는 매개변수다.
- **CEPHX**: Ceph 클러스터 내 모니터·OSD·클라이언트 간 상호 인증 프로토콜. 비활성화 시 중간자 공격(MitM)과 비인가 스토리지 접근에 노출된다.
- **Kerberos Keytab (`400`, 서비스 전용 소유자)**: Hadoop 서비스가 비밀번호 없이 Kerberos 티켓을 발급받는 키 파일. 소유자가 `root`이거나 권한이 `400`을 초과하면 CCE 취약으로 판정한다.
- **DTP (Data Transfer Protocol) & SASL RPC 암호화**: Hadoop 클라이언트↔NameNode 제어 통신은 SASL RPC 암호화로, 클라이언트↔DataNode 블록 전송은 DTP 암호화(`dfs.encrypt.data.transfer`)로 각각 보호한다.
- **WebHDFS (50070/50075)**: HDFS에 HTTP REST로 접근하는 기능. 설정이 생략되면 기본값이 `true`이므로 사용하지 않을 때는 명시적으로 `false`를 선언해야 한다.
- **BOSH UAA `idle-timeout` & `lockoutAfterFailures`**: UAA의 기본 세션 타임아웃은 1800초(30분), 패스워드 복잡도 제약은 전부 `0`이므로 배포 시 `600`초 이하와 `5`회 이하 잠금을 반드시 덮어써야 한다.

## Mental Models
- **분산 플랫폼의 '기본값(Default)'은 대부분 취약 상태다**: OpenStack의 `hash_algorithm = md5`·`admin_token = ADMIN`·Cinder `auth_strategy = noauth`, Hadoop의 `WebHDFS = true`·빈 ACL(`*`), BOSH의 `record_events = false`·UAA `idle-timeout = 1800`처럼 명시하지 않으면 곧바로 결함이 되는 항목부터 체크리스트 최상단에 올려라.
- **내부망이라고 평문·무인증(`insecure = True`)을 허용하지 마라**: OpenStack 제어면 15개 암호화 항목과 Hadoop RPC/DTP, Ceph CEPHX, BOSH↔UAA SSL은 모두 클러스터 내부 동서(East-West) 트래픽을 겨냥한다. TLS를 켤 때는 엔드포인트 `https://`와 인증서 검증(`insecure = False`)을 항상 한 쌍으로 확인하라.
- **서비스 데몬 계정과 사람 관리자 계정을 분리하라**: Ceph에서 `ceph` 계정을 운영자 SSH 계정으로 겸용하거나 Hadoop `.keytab` 소유자를 `root`로 두는 실수가 잦다. 데몬 계정은 프로세스·키 소유 전용으로 두고, 운영자는 별도 개인 계정과 `sudo`/UAA RBAC으로 분리해야 책임추적성이 산다.

## Anti-patterns
- **OpenStack `keystone.conf`만 `admin_token` 주석 처리하고 `keystone-paste.ini` 방치**: 미들웨어 파이프라인에서 `AdminTokenAuthMiddleware`를 빼지 않으면 점검 기준 미충족으로 취약 판정이 난다.
- **Horizon `password_validator` 기본 정규식(`.*`) 그대로 유지**: 설정 키가 존재하더라도 정규식이 `.*`이면 사실상 복잡도 검증이 없는 상태이므로 영문·숫자·특수문자 조합 정규식으로 교체해야 한다.
- **Ceph 배포 편의상 `root` SSH 직접 접속 및 `keyring` `644` 권한 방치**: 키링 파일에 Other 읽기 권한이 열리면 일반 계정이 클러스터 관리자 키를 그대로 복사해 전체 풀을 조작할 수 있다.
- **Hadoop Kerberos만 활성화하고 `hadoop-policy.xml`·`WebHDFS` 누락**: 인증은 걸었으나 `security.datanode.protocol.acl`이 `*`이거나 `50070`/`50075` 포트가 열려 있어 측면 침투 경로가 남는다.
- **BOSH Director 감사 로그 미활성화 및 UAA 30분 세션 방치**: 장애·침해 시 API 호출 이력이 남지 않고, 유휴 관리 세션이 30분간 살아 있어 세션 탈취 위험이 커진다.

## Code Examples

### 1. OpenStack 설정파일 소유권·권한 및 핵심 보안 매개변수 점검·조치
```bash
# [진단] 주요 서비스 설정파일 소유권 및 640 이하 권한 일괄 확인
ls -l /etc/keystone/keystone.conf /etc/openstack-dashboard/local_settings.py \
      /etc/nova/nova.conf /etc/cinder/cinder.conf \
      /etc/glance/glance-api.conf /etc/manila/manila.conf /etc/neutron/neutron.conf

# [조치] 소유권 및 640 권한 적용 (Keystone만 keystone:keystone)
chown keystone:keystone /etc/keystone/{keystone.conf,keystone-paste.ini,policy.json,logging.conf}
chmod 640 /etc/keystone/{keystone.conf,keystone-paste.ini,policy.json,logging.conf}
chown root:horizon /etc/openstack-dashboard/local_settings.py && chmod 640 /etc/openstack-dashboard/local_settings.py
chown root:nova /etc/nova/{nova.conf,api-paste.ini,policy.json,rootwrap.conf} && chmod 640 /etc/nova/{nova.conf,api-paste.ini,policy.json,rootwrap.conf}
chown root:cinder /etc/cinder/{cinder.conf,api-paste.ini,policy.json,rootwrap.conf} && chmod 640 /etc/cinder/{cinder.conf,api-paste.ini,policy.json,rootwrap.conf}
```

```ini
# /etc/keystone/keystone.conf
[DEFAULT]
# admin_token = ADMIN
max_request_body_size = 114688

[token]
hash_algorithm = sha256

# /etc/cinder/cinder.conf (Nova/Glance/Manila/Neutron 동일 패턴)
[DEFAULT]
auth_strategy = keystone
osapi_max_request_body_size = 114688
nas_secure_file_permission = auto
nas_secure_file_operations = auto
nova_api_insecure = False
glance_api_insecure = False
glance_api_servers = https://glance.internal:9292

[keystone_authtoken]
auth_uri = https://keystone.internal:5000
insecure = False

[KEY_MANAGER]
api_class = castellan.key_manager.barbican_key_manager.BarbicanKeyManager
```

```python
# /etc/openstack-dashboard/local_settings.py
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
DISALLOW_IFRAME_EMBED = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
PASSWORD_AUTOCOMPLETE = False
DISABLE_PASSWORD_REVEAL = True
ENFORCE_PASSWORD_CHECK = True
HORIZON_CONFIG["password_validator"] = {
    "regex": r"^(?=.*[A-Za-z])(?=.*\d)(?=.*[@$!%*#?&]).{8,}$",
    "help_text": _("영문, 숫자, 특수문자를 조합해 8자 이상 입력하세요."),
}
```

### 2. Ceph 키링·CEPHX·SELinux 점검 및 조치
```bash
# [진단]
ls -l /etc/ceph/*.keyring /etc/ceph/ceph.conf
ls -ld ~/.ssh && ls -l ~/.ssh
getenforce && ceph -v

# [조치]
chown root:root /etc/ceph/*.keyring && chmod 400 /etc/ceph/*.keyring
chmod o-w /etc/ceph/ceph.conf
chmod 700 ~/.ssh && chmod 600 ~/.ssh/id_rsa

# /etc/ceph/ceph.conf [global]
# auth_cluster_required = cephx
# auth_service_required = cephx
# auth_client_required = cephx
```

### 3. Hadoop Keytab·Kerberos·WebHDFS·암호화 설정
```bash
# [조치] 로컬 데이터·Keytab·HDFS 권한
chown -R hdfs:hadoop /home/hadoop/data/dfs/{name,data,journalnode}
chmod 700 /home/hadoop/data/dfs/{name,data,journalnode}
chown hdfs:hadoop hdfs.keytab && chmod 400 hdfs.keytab
chown yarn:hadoop yarn.keytab && chmod 400 yarn.keytab
chown mapred:hadoop mapred.keytab && chmod 400 mapred.keytab
hdfs dfs -chown hdfs:hadoop / /user && hdfs dfs -chmod 755 / /user
```

```xml
<!-- core-site.xml: Kerberos 및 SASL RPC 암호화 -->
<property><name>hadoop.security.authentication</name><value>kerberos</value></property>
<property><name>hadoop.security.authorization</name><value>true</value></property>
<property><name>hadoop.rpc.protection</name><value>privacy</value></property>

<!-- hdfs-site.xml: WebHDFS 비활성화 및 DTP 데이터 전송 암호화 -->
<property><name>dfs.webhdfs.enabled</name><value>false</value></property>
<property><name>dfs.encrypt.data.transfer</name><value>true</value></property>
<property><name>dfs.encrypt.data.transfer.cipher.suites</name><value>AES/CTR/NoPadding</value></property>
```

### 4. BOSH Director & UAA 핵심 설정
```yaml
# BOSH Director 매니페스트 (로그 활성화)
properties:
  director:
    events:
      record_events: true
    log_access_events: true

# uaa.yml (계정 잠금·타임아웃·HTTPS·로깅)
uaa:
  logging_level: INFO
  servlet:
    idle-timeout: 600
  authentication:
    policy:
      global:
        lockoutAfterFailures: 5
login:
  protocol: https
```

## Reference Tables

| 대상 기술 | 총 항목 | 영역별 항목 수 | 핵심 양호(Pass) 기준 및 임계치 | 주요 점검 명령·설정 파일 |
| :--- | :---: | :--- | :--- | :--- |
| **OpenStack** (2.29) | **47** | 파일권한 14 / 암호화 15 / 보안설정 18 | 7개 서비스 설정파일 **`640` 이하**(Keystone `keystone:keystone`, 그 외 `root:<svc>`), `hash_algorithm = sha256`, 전 구간 `https://` + `insecure = False`, `use_ssl = True`, `max_request_body_size = 114688`, `admin_token` 제거, Horizon 8종 옵션, `auth_strategy = keystone`, `BarbicanKeyManager` | `ll /etc/{keystone,nova,cinder,glance,manila,neutron}/*`, `local_settings.py`, `netstat -tnlp` |
| **Ceph** (2.33) | **7** | 파일·디렉터리 3 / 보안설정 3 / 패치 1 | `*.keyring` `root`/관리자·**`400`**, `~/.ssh` **`700`**·키 **`600`**, `ceph.conf` `o-w`, **CEPHX** 활성, `root`/`ceph` 외 별도 관리자, **SELinux** 활성, 최신 패치 | `ls -l /etc/ceph/*.keyring`, `ceph.conf`, `/etc/sudoers`, `getenforce`, `ceph -v` |
| **Hadoop** (2.34) | **9** | 파일·디렉터리 1 / 파일·서비스 1 / 보안설정 5 / 패치·로그 2 | 로컬 `name`/`data`/`journalnode` **`700`**, HDFS `/`·`/user` **`755`**, `.keytab` 서비스 소유자·**`400` 이하**, Kerberos 활성, `hadoop-policy.xml` `*` 제거, `WebHDFS = false`, SASL RPC + DTP 암호화, 4개 XML 로그 기록, 최신 패치 | `hdfs dfs -ls`, `core-site.xml`, `hdfs-site.xml`, `hadoop-policy.xml`, `hadoop version` |
| **BOSH (Director)** (2.38) | **5** | 보안설정 3 / 로그·패치 2 | 사용자 계정 생성 또는 UAA 위임, `uaac users` 불필요 권한·계정 제거, Director↔UAA SSL 인증서, `record_events = true` & `log_access_events = true`, 최신 패치 | Director 매니페스트, `uaac users`, `bosh env` |
| **BOSH (UAA)** (2.39) | **6** | 보안설정 4 / 로그·패치 2 | `lockoutAfterFailures` **≤ 5회**, 패스워드 복잡도(3종 8자+ / 2종 10자+), `idle-timeout` **≤ 600초(10분)**, `login.protocol: https`, `uaa.logging_level` **INFO 이상**, 최신 패치 | `uaa.yml` (`client.secret.policy.global`, `uaa.servlet.idle-timeout`, `login.protocol`) |

## Worked Example
**시나리오: 공공 IaaS(OpenStack + Ceph 백엔드) 및 PaaS(BOSH) 정기 CCE 점검·조치**
1. **OpenStack 컨트롤러·스토리지 노드 진단**: 스크립트로 7개 서비스 설정파일 권한을 수집해 `644`로 열려 있던 `/etc/cinder/cinder.conf`와 `/etc/neutron/neutron.conf`를 `root:cinder`/`root:neutron` `640`으로 교정한다. `keystone.conf`에서 `hash_algorithm = md5`와 주석 해제된 `admin_token`을 발견해 `sha256`으로 바꾸고 `keystone-paste.ini`의 `AdminTokenAuthMiddleware`까지 동시 제거한다.
2. **내부 TLS·Horizon·볼륨 암호화 일괄 보완**: Cinder의 `auth_strategy = noauth`를 `keystone`으로 변경하고, Nova·Cinder·Glance·Manila·Neutron의 `[keystone_authtoken]`에 `https://`와 `insecure = False`를 적용한다. Horizon `local_settings.py`에 쿠키 `SECURE`/`HTTPONLY`, `DISABLE_PASSWORD_REVEAL = True`, `ENFORCE_PASSWORD_CHECK = True`를 반영하고, Cinder·Nova `[KEY_MANAGER]`에 `BarbicanKeyManager`를 연동한다.
3. **Ceph 백엔드 및 BOSH PaaS 마무리**: Ceph 모니터·OSD 노드에서 `*.keyring`을 `400`으로, `ceph.conf`의 `[global]`에 `cephx`를 확인하고 `getenforce`가 `Enforcing`인지 점검한다. PaaS 영역의 BOSH Director 매니페스트에서 `record_events`/`log_access_events`를 `true`로 켜고, `uaa.yml`의 `idle-timeout`을 기본 `1800`에서 `600`으로, `lockoutAfterFailures`를 `5`로 낮춘 뒤 재배포하고 증적 스크린샷을 CSAP 3.3.2 점검 결과서에 첨부한다.

## Key Takeaways
- OpenStack 47개 항목은 **권한(`640`, Keystone만 `keystone:keystone`) + 내부 TLS(`https://` & `insecure=False`) + 기본값 제거(`admin_token`, `md5`, `noauth`)** 3축으로 자동화 점검 스크립트를 짜면 심사 대응 시간을 대폭 줄일 수 있다.
- Ceph은 **`*.keyring` `400` 권한, CEPHX 인증, `root`/`ceph` 외 별도 관리자 계정, SELinux 활성화** 4가지가 핵심이며, `ceph` 데몬 계정을 관리용으로 쓰면 안 된다.
- Hadoop은 Kerberos 활성화만으로 끝나지 않는다. **`.keytab` `400`(비-root 소유), `hadoop-policy.xml` `*` 제거, WebHDFS 비활성화(`50070`/`50075`), SASL RPC + DTP 암호화**를 세트로 맞춰야 한다.
- BOSH는 Director에서 **UAA 위임·SSL·이벤트/접근 로그 활성화**를, UAA에서 **5회 잠금·10분(600초) 타임아웃·복잡도·HTTPS·INFO 이상 로깅**을 한 쌍으로 점검한다.

## Connects To
- **[ch04 (3. 자산관리 — 3.3.2 취약점 점검)](ch04-asset-and-risk-management.md)**: 연 1회 이상 수행하는 CCE 취약점 점검 대상에 OpenStack·Ceph·Hadoop·BOSH 자산을 누락 없이 포함해야 한다.
- **[ch10 (9. 가상화 보안)](ch10-virtualization-security.md)**: 하이퍼바이저·컨트롤러 관리망 분리(9.1.4) 및 가상자원·볼륨 안전 관리와 OpenStack Nova/Cinder 하드닝이 직접 맞물린다.
- **[ch11 (10. 접근통제)](ch11-access-control.md)**: 1인 1계정, 5회 잠금, 10분 타임아웃, 패스워드 복잡도 기준이 BOSH UAA·Ceph 관리자 계정 규칙과 동일하게 적용된다.
- **[ch12 (11. 네트워크 보안)](ch12-network-security.md)**: 11.1.4 전송구간 암호화(TLS 1.2+, SHA-256+) 기준이 OpenStack 내부 TLS, Hadoop RPC/DTP, BOSH HTTPS의 상위 근거가 된다.
- **[ch13 (12. 데이터 보호 및 암호화)](ch13-data-protection-and-encryption.md)**: 12.3.1~12.3.2 저장 데이터 암호화와 키 분리 보관(KMS/HSM)이 Cinder `BarbicanKeyManager` 및 Ceph 키링 보호로 구현된다.
