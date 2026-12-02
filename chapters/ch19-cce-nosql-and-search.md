# Chapter 19: 클라우드 CCE 취약점 점검 — NoSQL·검색·시계열 DB (Redis, Elasticsearch, MongoDB, CouchDB, InfluxDB)

## Core Idea

NoSQL·검색·시계열 데이터베이스는 RDBMS와 출발점이 다르다. 개발 편의와 성능을 우선해 **설치 직후 인증이 꺼져 있거나(`requirepass` 미설정, `authorization` 부재, `auth-enabled=false`) HTTP/REST 관리 인터페이스가 평문으로 열려 있는 경우**가 많다. KISA 「클라우드 취약점 점검 가이드(2024.06)」는 클라우드에서 폭넓게 쓰이는 5종 비관계형 DB(Redis, Elasticsearch, MongoDB, CouchDB, InfluxDB)에 대해 총 **45개 CCE 항목**을 규정한다. 핵심은 "인증 강제 켜기 → 바인딩·TLS로 통신 잠그기 → 위험 명령·익명 인터페이스 제거 → 설정/패스워드 파일 권한(`600`/`640`/`660`/`750`) 차단 → 감사·쿼리 로그 활성화" 순서로 기본 노출면을 없애는 것이다.

## Frameworks Introduced

### 1. NoSQL "Default-Open" 차단 5단계 프레임워크
- **When to use**: 캐시(Redis), 로그·검색(Elasticsearch), 문서 DB(MongoDB·CouchDB), 모니터링 시계열 DB(InfluxDB)를 클라우드 VM·컨테이너에 배포하거나 CSAP 3.3.2 점검을 수행할 때 적용한다.
- **How**:
  1. **인증 활성화 및 기본 계정 교체**: Redis `requirepass`, MongoDB `security.authorization: enabled` + 관리자 계정 생성, Elasticsearch X-Pack/Search-Guard 인증 활성화 및 `elastic/changeme`·`admin/admin` 변경, CouchDB `admin` 이름 변경 및 PBKDF2/bcrypt 적용, InfluxDB v1 `auth-enabled = true`(v2는 기본 활성)를 최우선 적용한다.
  2. **바인딩·IP 통제 및 전송 암호화(TLS)**: `bind`/`bindIp`/`network.host`/`bind_address`를 `127.0.0.1` 또는 인가된 내부 IP로 제한한다. HTTP/REST 기반인 CouchDB(`ssl.enable=true`)와 InfluxDB(`https-enabled=true` 또는 `tls-key`/`tls-cert`)는 전송 구간 암호화를 켠다.
  3. **위험 명령·익명 엔드포인트 제거**: Redis `rename-command CONFIG ""` 및 `replica-read-only yes`, MongoDB HTTP 인터페이스 비활성화(또는 인증 강제)와 `root` 대신 최소 역할 조합, CouchDB DB별 `_security` 사용자·Roles 지정과 세션 타임아웃 **600초(10분) 이하**를 적용한다.
  4. **설정·데이터·자격증명 파일 권한 제한**: 모든 DB에서 `other` 권한을 제거한다. 설정 파일은 Redis `600`, CouchDB·InfluxDB `640`, Elasticsearch `660`, MongoDB 실행·설정 파일 및 Redis/Elasticsearch 디렉터리는 `750` 이하로 맞춘다. InfluxDB 자격증명 파일(`meta.db`/`influxd.bolt`)은 소유자 `influxdb`와 `640` 이하로 잠근다.
  5. **로그 활성화·백업·패치**: Slowlog/감사로그/쿼리로그를 켜고, MongoDB·CouchDB는 로그 백업 정책까지 문서화한다. 특히 InfluxDB v1은 2021년 10월 `v1.8.10` 이후 업데이트가 중단됐으므로 v2 마이그레이션을 검토한다.
- **Why it works / Failure mode**: NoSQL 침해사고의 압도적 다수는 0-day가 아니라 `0.0.0.0` 바인딩 + 무인증 노출에서 발생한다. 1~3단계만 닫아도 자동화 스캔·랜섬웨어 공격의 대부분을 차단할 수 있다.

### 2. 버전·플러그인 분기 점검 프레임워크
- **When to use**: 같은 DB 제품이라도 메이저 버전이나 보안 플러그인에 따라 설정 경로·명령어가 완전히 갈리는 환경에서 점검 스크립트를 작성할 때 사용한다.
- **How**:
  1. **Elasticsearch 분기**: X-Pack(v5~6 `bin/x-pack/users`, v7+ `bin/elasticsearch-users`·`xpack.security.audit.enabled: true`) vs Search-Guard(`sg_internal_users.yml`, `sg_roles_mapping.yml`, `tools/` 스크립트 `750`).
  2. **InfluxDB 분기**: v1(`/etc/influxdb/influxdb.conf`, `auth-enabled`, `https-enabled`, `meta.db`, `influx -version`) vs v2(`/etc/influxdb/config.toml`, 기본 인증, `tls-key`/`tls-cert`, `influxd.bolt`, `flux-log-enabled`, `influxd version`).
  3. **MongoDB 분기**: v3.0 이하(`auth=true`, v2.6 이하 `db.removeUser()`) vs 최신 YAML(`security.authorization: enabled`, `db.dropUser()`, `mongosh`).
- **Why it works / Failure mode**: v1 설정 파일 경로만 조회하는 점검 스크립트를 InfluxDB v2에 돌리면 설정이 없다고 오탐하거나 실제 `config.toml` 취약점을 놓친다.

## Key Concepts

- **`requirepass` & `rename-command CONFIG ""` (Redis)**: Redis 클라이언트 인증 비밀번호를 강제하고, 런타임에 설정을 바꿔 원격 코드 실행·파일 덮어쓰기로 악용되는 `CONFIG` 명령을 비활성화(또는 추측 불가한 이름으로 변경)한다.
- **`replica-read-only yes` (Redis)**: Master-Slave(Replica) 복제 구조에서 복제본의 쓰기를 막아 데이터 정합성 훼손과 비인가 변조를 차단한다.
- **X-Pack vs Search-Guard (Elasticsearch)**: Elasticsearch 인증·감사 구현체 2종. X-Pack은 기본 계정 `elastic / changeme`, Search-Guard는 `admin / admin`을 가지므로 설치 직후 반드시 비활성화하거나 교체해야 하며, `curl localhost:9200`이 무인증으로 응답하면 즉시 취약이다.
- **`security.authorization: enabled` & 역할 분리 (MongoDB)**: 데몬 기동 시 인증을 강제하는 핵심 옵션. 관리자 계정 생성 시 최고 권한 `root` 대신 `readWriteAnyDatabase`, `userAdminAnyDatabase`, `dbAdminAnyDatabase` 조합을 부여하는 것이 KISA 가이드 기준이다.
- **CouchDB Fauxton(`/_utils/`) & `chttpd_auth.timeout`**: CouchDB는 포트 `5984`의 HTTP REST API와 웹 콘솔(`/_utils/`)로 관리된다. `local.ini`에서 `[admins]` 기본 계정명을 바꾸고, `[chttpd_auth] timeout`을 **600초(10분) 이하**, `[ssl] enable = true`로 설정한다.
- **`meta.db` / `influxd.bolt` (InfluxDB)**: InfluxDB의 사용자·패스워드·토큰 메타데이터가 저장되는 핵심 파일(v1은 `meta.db`, v2는 `influxd.bolt`). 소유자를 `influxdb`로, 권한을 `640` 이하로 제한해야 한다.
- **`flux-log-enabled` / `query-log-enabled` (InfluxDB)**: 시계열 DB는 대량 메트릭 수집 특성상 쿼리 로그가 꺼져 있기 쉽다. v1은 `query-log-enabled = true`·`[http] log-enabled = true`, v2는 `flux-log-enabled = true`·`log-level = info`로 활성화한다.

## Mental Models

- **"인메모리·검색·메트릭 DB도 데이터 저장소다" 원칙**: 현장에서는 RDBMS만 빡빡하게 점검하고 Redis(세션·토큰 저장), Elasticsearch(개인정보 포함 앱 로그), InfluxDB(인프라 지표)를 "캐시/로그용"이라며 방치하는 경우가 흔하다. CSAP 3.1.1 자산대장과 3.3.2 점검에서 비관계형 DB는 RDBMS와 똑같은 무게로 심사된다.
- **HTTP/REST DB는 웹 서버처럼 다뤄라**: Elasticsearch(`9200`), CouchDB(`5984`), InfluxDB(`8086`), MongoDB HTTP 인터페이스는 브라우저나 `curl` 한 줄로 데이터가 통째로 쏟아진다. 인증, IP 바인딩, TLS, 세션 타임아웃 네 가지를 웹/WAS 수준으로 함께 잠가야 한다.
- **EOL(지원 종료) 버전은 설정이 완벽해도 취약하다**: InfluxDB v1은 2021년 10월 `v1.8.10`을 끝으로 보안 패치가 멈췄다. 설정 7개 항목을 모두 양호로 맞춰도 8번째 '최신 보안 패치'에서 걸리므로, 신규 구축은 v2 이상을 쓰고 기존 v1은 전환 계획과 대체 통제를 문서화하라.
- **파일 권한 스펙트럼을 정확히 구분하라**: 설정 파일 기준이 DB마다 조금씩 다르다. Redis `redis.conf`는 **`600`**, CouchDB `local.ini`·InfluxDB `config.toml`/`meta.db`/`influxd.bolt`는 **`640`**, Elasticsearch `elasticsearch.yml`은 **`660`**, MongoDB 실행·설정 파일과 Redis/Elasticsearch 디렉터리는 **`750`** 이하다.

## Anti-patterns

- **Redis에 `requirepass`만 걸고 `CONFIG` 명령을 열어두는 구성**: 인증이 뚫리거나 내부 앱이 침해되면 공격자가 `CONFIG SET dir`·`CONFIG SET dbfilename`으로 SSH 키나 크론탭을 덮어쓸 수 있다. `rename-command CONFIG ""`를 반드시 병행한다.
- **Elasticsearch `curl localhost:9200` 무인증 응답 방치**: 방화벽 뒤 내부망이라는 이유로 X-Pack 보안을 끄고 운영하면, SSRF 취약점 하나로 클러스터 전체 인덱스가 탈취·삭제된다.
- **MongoDB `authorization: enabled` 설정 전 관리자 계정 미생성 또는 `root` 남용**: 관리자 계정 없이 인증을 켜면 운영자가 잠기고, 반대로 모든 운영 계정에 `root` 역할을 주면 최소 권한 원칙이 무너진다.
- **CouchDB `_security` 미설정(Admin Party / 익명 읽기·쓰기)**: 관리자 계정만 만들고 개별 데이터베이스의 사용자·Roles(`_security`)를 비워두면 일반 사용자가 임의로 문서를 읽고 수정할 수 있다.
- **InfluxDB v2에서 `config.toml`과 데몬 실행 인자 불일치**: `config.toml`에 `tls-key`/`tls-cert`나 `flux-log-enabled`를 적어두었더라도 실제 `influxd` 프로세스 인자나 `influx server-config`에 반영되지 않아 점검 시 취약으로 판정되는 사례가 잦다.

## Code Examples

### 1. Redis — 인증·바인딩·복제본·위험명령·권한·로그 하드닝
```conf
# /etc/redis/redis.conf (권한: chmod 600, 데이터 디렉터리: chmod 750)
requirepass Str0ng!Redis#Pass2024
bind 127.0.0.1 10.0.2.20
replica-read-only yes
rename-command CONFIG ""
rename-command FLUSHALL ""
loglevel notice
slowlog-log-slower-than 100
```
```bash
chmod 750 /var/lib/redis
chmod 600 /etc/redis/redis.conf
redis-cli -h 127.0.0.1 -p 6379 -a 'Str0ng!Redis#Pass2024' info server | grep redis_version
```

### 2. Elasticsearch (v7.0+ X-Pack) — 인증·감사로그·네트워크·파일 권한
```yaml
# /etc/elasticsearch/elasticsearch.yml (권한: chmod 660)
network.host: 10.0.2.30
xpack.security.enabled: true
xpack.security.audit.enabled: true
```
```bash
# 초기 패스워드 설정 및 불필요 계정 제거
/usr/share/elasticsearch/bin/elasticsearch-setup-passwords interactive
/usr/share/elasticsearch/bin/elasticsearch-users list
/usr/share/elasticsearch/bin/elasticsearch-users userdel test_user

# 무인증 차단 확인 (401 Unauthorized 응답이 정상)
curl -i http://10.0.2.30:9200

# 디렉터리 및 설정 파일 권한 제한
chmod 750 /usr/share/elasticsearch /usr/share/elasticsearch/plugins
chmod 660 /etc/elasticsearch/elasticsearch.yml
```

### 3. MongoDB — 관리자 계정·인증 강제·바인딩·파일 권한
```javascript
// mongosh에서 불필요 DB/계정 정리 및 최소권한 관리자 생성 (root 지양)
show dbs;
use test_db; db.dropDatabase();

use admin;
show users;
db.dropUser("temp_user");
db.createUser({
  user: "db_admin",
  pwd: "Str0ng!Mongo#2024",
  roles: ["readWriteAnyDatabase", "userAdminAnyDatabase", "dbAdminAnyDatabase"]
});
```
```yaml
# /etc/mongod.conf (소유자: dba:dba, 권한: chmod 750)
net:
  bindIp: 127.0.0.1,10.0.2.40
security:
  authorization: enabled
systemLog:
  destination: file
  path: /var/log/mongodb/mongod.log
```

### 4. CouchDB — 기본 관리자명 변경·IP·SSL·타임아웃·로그
```ini
# /opt/couchdb/etc/local.ini (관리자 소유, chmod 640)
[admins]
couch_ops_adm = -pbkdf2-hashed-password-value

[chttpd]
bind_address = 10.0.2.50

[chttpd_auth]
timeout = 600

[ssl]
enable = true
cert_file = /etc/couchdb/cert/server.crt
key_file = /etc/couchdb/cert/server.key

[log]
level = info
```

### 5. InfluxDB (v2 기준) — TLS·로그·자격증명/설정 파일 권한
```toml
# /etc/influxdb/config.toml (소유자: influxdb, chmod 640)
tls-cert = "/etc/influxdb/cert/server.crt"
tls-key = "/etc/influxdb/cert/server.key"
flux-log-enabled = true
log-level = "info"
```
```bash
# 계정·설정·버전 확인 및 파일 권한 조치
influx user list
influx server-config
influxd version
chown influxdb:influxdb /var/lib/influxdb/influxd.bolt /etc/influxdb/config.toml
chmod 640 /var/lib/influxdb/influxd.bolt /etc/influxdb/config.toml
```

## Reference Tables

### 5종 NoSQL·검색·시계열 DB CCE 점검 항목 수 및 핵심 양호 기준 매트릭스

| DBMS | 총 항목 | 영역별 구성 | 인증·계정 핵심 기준 | 네트워크·TLS·기능 제한 기준 | 파일·디렉터리 권한 기준 | 로그·패치 핵심 기준 |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **Redis** (2.12) | **8** | 보안(4)·권한(2)·패치/로그(2) | `requirepass` 패스워드 설정 | `bind` 인가 IP 한정, `replica-read-only yes`, `rename-command CONFIG ""` | 데이터 디렉터리 **750 이하**, `redis.conf` **600 이하** | `slowlog-log-slower-than` 설정, `loglevel notice`, 최신 패치 |
| **Elasticsearch** (2.13) | **10** | 보안(4)·권한(4)·패치/로그(2) | X-Pack/Search-Guard 인증 활성, 기본 계정(`elastic`/`admin`) 변경·비활성, 불필요 계정 삭제 | `network.host` 인가 IP 한정 (`curl :9200` 무인증 차단) | 설치·`plugins`·Search-Guard `tools/` **750 이하**, 설정 파일(`elasticsearch.yml`, `sgconfig`) **660 이하** | `xpack.security.audit.enabled: true` (미사용 시 `elasticsearch.log` 주기 검토), 최신 패치 |
| **MongoDB** (2.14) | **9** | 계정(4)·권한(3)·패치/로그(2) | `security.authorization: enabled`(v3.0 이하 `auth=true`), 관리자 계정 생성(`root` 지양), 불필요 DB·컬렉션·계정 삭제 | `bindIp` 인가 IP 한정, HTTP 인터페이스 미사용 또는 인증 창 강제 | 실행 파일(`/usr/bin/mongo*`)·설정 파일(`/etc/mongod.conf`) 별도 소유자 + **750 이하** | 로그 경로 확인 + 백업 정책·주기적 백업, 최신 패치 |
| **CouchDB** (2.17) | **10** | 계정(2)·보안(6)·패치/로그(2) | 기본 `admin` 이름 변경, 불필요 관리자/`_users` 삭제, `PBKDF2`/`bcrypt`/`Scrypt`, DB별 사용자·Roles 정의 | `chttpd.bind_address` 인가 IP 한정, `ssl.enable=true`, `[chttpd_auth]` 섹션 `timeout` **600(10분) 이하** | `default.ini`/`local.ini`/`*.d/` 관리자 소유 + **640 이하** | `log.level` `none` 이외(기본 `info`) + 백업 정책, 최신 패치 |
| **InfluxDB** (2.20) | **8** | 보안(4)·권한(2)·패치/로그(2) | v1 `auth-enabled=true`(v2 기본 활성), 불필요 계정·권한 제거 | v1 `https-enabled=true` / v2 `tls-key`·`tls-cert`, `iptables`·`hosts.allow/deny`·방화벽 IP 제한 | 패스워드 파일(`meta.db`/`influxd.bolt`)·설정 파일(`influxdb.conf`/`config.toml`) 소유자 `influxdb` + **640 이하** | v1 `query-log-enabled`·HTTP 로그 / v2 `flux-log-enabled=true`·`log-level=info`, v1은 EOL(v1.8.10) 주의 |

## Worked Example

**시나리오: 클라우드 보안관제 스택(Elasticsearch + Redis) 배포 전 CCE 일괄 점검**

1. **점검 배경**: 공공 SaaS 모니터링 파이프라인에 캐시용 Redis 7과 로그 수집용 Elasticsearch 8을 구축했다. CSAP 사후평가를 앞두고 18개 항목(Redis 8 + Elasticsearch 10)을 사전 점검했다.
2. **발견된 취약점**:
   - **Redis**: `requirepass`가 주석 처리되어 있었고, `rename-command CONFIG ""` 미설정, `redis.conf` 권한이 `644`였다.
   - **Elasticsearch**: 테스트 편의를 위해 `xpack.security.audit.enabled`를 꺼두었고, `plugins` 디렉터리가 `755`, 테스트 계정 `kibana_tmp`가 남아 있었다.
3. **조치 및 검증**:
   - Redis `redis.conf`에 `requirepass`, `bind 10.0.2.20`, `replica-read-only yes`, `rename-command CONFIG ""`, `loglevel notice`를 반영하고 `chmod 600 /etc/redis/redis.conf`, `chmod 750 /var/lib/redis`를 적용했다. 재기동 후 무인증 `PING`이 `NOAUTH`로 거절되고 `CONFIG GET *`가 `unknown command`로 차단됨을 확인했다.
   - Elasticsearch에서 `elasticsearch-users userdel kibana_tmp`로 테스트 계정을 삭제하고, `elasticsearch.yml`에 `xpack.security.audit.enabled: true`를 추가한 뒤 `chmod 750 /usr/share/elasticsearch/plugins`, `chmod 660 /etc/elasticsearch/elasticsearch.yml`을 적용했다. `/var/log/elasticsearch/*_audit.json` 생성과 `curl http://10.0.2.30:9200`의 `401` 응답을 캡처해 CSAP 3.3.2 조치 증적으로 제출했다.

## Key Takeaways

- NoSQL·검색·시계열 DB CCE 점검의 제1원칙은 **인증 강제 활성화**다(`requirepass`, `authorization: enabled`, X-Pack/Search-Guard, `auth-enabled=true`).
- 네트워크 바인딩(`bind`/`bindIp`/`network.host`/`bind_address`)을 인가 IP로 좁히고, HTTP 기반 DB(CouchDB·InfluxDB)는 반드시 TLS/HTTPS를 켠다.
- Redis `CONFIG` 명령 비활성화, MongoDB HTTP 인터페이스 차단 및 `root` 역할 회피, CouchDB 600초 세션 타임아웃처럼 **제품별 치명적 기본값**을 놓치지 마라.
- 파일 권한 기준(`600` Redis 설정, `640` CouchDB·InfluxDB 설정/자격증명, `660` ES 설정, `750` 디렉터리·실행파일)에서 `other` 권한을 전면 제거한다.
- InfluxDB v1처럼 보안 업데이트가 종료된 버전은 설정 하드닝만으로 패치 항목을 통과할 수 없으므로 v2 업그레이드와 대체 통제를 계획에 포함해야 한다.

## Connects To

- **관련 챕터**: [ch04](ch04-asset-and-risk-management.md)(3.3.2 기술적 취약점 점검 — CCE 대상 자산 확정 및 미조치 대체통제), [ch11](ch11-access-control.md)(10장 접근통제 — 계정·권한·세션 타임아웃), [ch12](ch12-network-security.md)(11장 네트워크 보안 — DB 망분리·전송구간 TLS 1.2+), [ch13](ch13-data-protection-and-encryption.md)(12장 데이터 보호·암호화 — 패스워드 해시·키 관리), [ch18](ch18-cce-rdbms.md)(관계형 DB CCE 점검).
- **원전 기준**: KISA 「클라우드 취약점 점검 가이드(2024.06)」 2.12 Redis, 2.13 Elasticsearch, 2.14 MongoDB, 2.17 CouchDB, 2.20 InfluxDB.
