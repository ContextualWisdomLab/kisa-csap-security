# Chapter 18: 클라우드 CCE 취약점 점검 — 관계형 DB (MySQL, MS-SQL, PostgreSQL, Cubrid, SQLite, Tibero, Oracle)

## Core Idea

관계형 데이터베이스(RDBMS) CCE 점검의 본질은 **기본값의 위험을 지우고 권한·경로·암호·감사의 4대 방어선을 닫는 작업**이다. KISA 「클라우드 취약점 점검 가이드(2024.06)」는 클라우드에서 널리 쓰이는 7종 RDBMS(MySQL, MS-SQL, PostgreSQL, Cubrid, SQLite, Tibero, Oracle)에 걸쳐 총 **64개 점검 항목**을 정의한다. 벤더마다 문법과 설정 파일은 다르지만, 실제 심사에서 부적합이 터지는 지점은 결국 같다. 기본 계정·샘플 DB 방치, 과도한 관리자·`PUBLIC` 권한, 취약한 해시(SHA-1/MD5)와 평문 저장, 느슨한 OS 파일 권한(640/600/700/750 초과), 감사 로그 미설정이다.

## Frameworks Introduced

### 1. RDBMS CCE 4대 방어선 점검 프레임워크
- **When to use**: CSAP 연 1회 정기 취약점 점검(3.3.2), 신규 DB 인스턴스 프로비저닝, 골든 이미지·Terraform/Ansible 베이스라인 수립 시 적용한다.
- **How**:
  1. **계정·인증 경계(Identity & Auth)**: 기본 계정(`sa`, `scott`, `dbsnmp`, 익명 계정)과 퇴직·테스트 계정을 제거한다. 패스워드 복잡도(3종 8자리 이상 또는 2종 10자리 이상, Oracle/Tibero는 `DBA_PROFILES`로 만료 90일·잠금 임계치 적용)와 SHA-256 이상 암호화 알고리즘(`caching_sha2_password`, `SCRAM-SHA-256`, Cubrid SHA-512, SQLCipher 4.0+)을 강제한다.
  2. **최소 권한·위험 기능 차단(Least Privilege & Surface Reduction)**: 최고 권한(`sysadmin`, `Superuser`, `Create Role`, `SYSDBA`, `GRANT OPTION`)을 소수 DBA로 한정한다. 일반 사용자의 시스템 테이블(`mysql.user`, `SYS`/`DBA_%`) 접근, `public` 스키마·`PUBLIC` Role, MS-SQL `xp_cmdshell`·레지스트리 확장 프로시저 7종, Oracle `OS_ROLES`·`REMOTE_OS_ROLES`·`REMOTE_OS_AUTHENT`를 차단한다.
  3. **호스트·네트워크 격리(OS & Network Isolation)**: DBMS 데몬을 `root`가 아닌 전용 OS 계정(`mysql`, `cubrid`, `postgres`)으로 구동하고, 설정 파일(`640` 또는 `600`), 데이터 디렉터리(`700`), 실행 파일(`750`, Tibero 가이드 기준 `640`으로 other 차단)의 권한을 조인다. `listen_addresses`·`pg_hba.conf`·방화벽으로 접속 IP를 한정한다.
  4. **감사·복구·패치 위생(Audit, Recovery & Patch)**: 감사·쿼리 로그(`general_log`/`slow_query_log`, 로그인 감사, `log_statement`, `SQL_LOG`, `WAL`, `AUDIT_TRAIL=OS`, `ARCHIVELOG`)를 켜고 백업 정책과 연결한다. 최신 보안 패치(운영상 불가 시 알려진 취약점이 없는 버전)를 유지한다.
- **Why it works / Failure mode**: 계정만 정리하고 `pg_hba.conf`에 `trust`를 남기거나, DB 내부 권한을 잠그고 `my.cnf`를 `644`로 열어두면 OS 일반 계정이 설정을 읽어 우회한다. 네 층을 한 세트로 점검해야 감사와 실제 방어가 함께 닫힌다.

### 2. RDBMS 유형별(엔터프라이즈·오픈소스·임베디드) 차등 점검 프레임워크
- **When to use**: 멀티 DB 클라우드 환경에서 자산별 점검 스크립트와 증적 항목을 설계할 때 사용한다.
- **How**:
  1. **엔터프라이즈형 (Oracle 12개, Tibero 9개, MS-SQL 8개)**: 프로파일 기반 패스워드 정책(`DBA_PROFILES`), OS 인증 우회 차단(`REMOTE_OS_AUTHENT=FALSE`, `SQLNET.AUTHENTICATION_SERVICES=(NONE)`), 위험 내장 프로시저(`xp_cmdshell`, `xp_reg*`, `UTL_*`)와 `ARCHIVELOG`·백업 정책이 핵심이다.
  2. **오픈소스 서버형 (PostgreSQL 11개, MySQL 9개, Cubrid 9개)**: 데몬 실행 계정(`root` 금지), `WITH GRANT OPTION`·`public` 스키마 회수, `pg_hba.conf` 인증 방식(`scram-sha-256`)과 데모 DB(`demodb`) 삭제, `validate_password` 컴포넌트 활성화가 핵심이다.
  3. **임베디드 파일형 (SQLite 6개)**: 네트워크 리스너와 계정 개념이 없으므로 DB 파일 권한(`640`), 실행 파일(`750`, 별도 소유자), `SQLCipher 4.0+` 기반 파일 암호화(SHA-256+), `WAL` 저널 모드가 곧 전체 보안선이다.
- **Why it works / Failure mode**: SQLite에 계정 점검을 적용하려 하거나, PostgreSQL에 `listen_addresses`만 보고 `pg_hba.conf`를 빼먹으면 점검이 헛돈다. DB 아키텍처에 맞는 핵심 위험 지점을 정확히 짚어야 한다.

## Key Concepts

- **`validate_password` 컴포넌트 (MySQL)**: MySQL 5.6+에서 제공하는 패스워드 복잡도 검증 모듈. `LOW`(8자+), `MEDIUM`(영문 대소문자·숫자·특수문자 조합 8자+), `STRONG`(MEDIUM + 금칙어 사전) 중 **`MEDIUM` 또는 `STRONG`**이어야 양호하다.
- **`caching_sha2_password` / `SCRAM-SHA-256`**: SHA-1·MD5 기반 레거시 인증을 대체하는 SHA-256 이상 패스워드 인증·해시 체계. MySQL 8.0+와 최신 PostgreSQL의 기본값이지만, 구버전 마이그레이션 계정에 옛 해시가 남는 경우가 많아 `mysql.user.plugin`과 `pg_shadow.passwd`를 직접 확인해야 한다.
- **`xp_cmdshell` 및 `xp_reg*` 확장 저장 프로시저 (MS-SQL)**: DB 세션에서 OS 셸 명령을 실행하거나 Windows 레지스트리를 읽고 쓰는 확장 프로시저. `xp_cmdshell`은 `0(false)`으로 끄고, 레지스트리 프로시저 7종(`xp_regread`, `xp_regwrite`, `xp_regenumvalues`, `xp_regdeletevalue`, `xp_regremovemultistring`, `xp_readdmultistring`, `xp_redeletekey`)은 `public`/`guest` 권한을 회수한다.
- **`pg_hba.conf` & `public` 스키마 (PostgreSQL)**: `pg_hba.conf`는 클라이언트 IP·DB·계정별 인증 방식(`scram-sha-256`, `cert`, `pam`, 로컬 `peer`)을 통제한다. `public` 스키마는 모든 계정이 객체를 생성·조회할 수 있는 기본 공간이므로 `REVOKE ALL ON SCHEMA public FROM PUBLIC;`으로 닫는다(v15+는 `pg_database_owner` 기본 부여).
- **`SQLCipher` & `WAL` 모드 (SQLite)**: SQLite는 내장 암호화가 없어 `SQLCipher` 4.0.0 이상(SHA-256+, 4.0 미만은 SHA-1)으로 DB 파일을 암호화하고, `PRAGMA journal_mode=WAL;`로 트랜잭션 로그를 활성화한다.
- **`DBA_PROFILES` & `ARCHIVELOG` (Tibero / Oracle)**: `PASSWORD_LIFE_TIME(90일)`, `FAILED_LOGIN_ATTEMPTS(3회)`, `PASSWORD_VERIFY_FUNCTION`으로 계정 정책을 강제한다. Tibero는 `V$DATABASE.LOG_MODE`가 `ARCHIVELOG`여야 장애 복구와 변경 추적 기준을 충족한다.
- **`SQLNET.AUTHENTICATION_SERVICES=(NONE)` & `REMOTE_OS_ROLES=FALSE` (Oracle)**: OS 계정 인증을 이용한 비밀번호 없는 `SYSDBA` 로그인과 원격 OS 그룹 기반 권한 위임을 차단하는 핵심 파라미터다.
- **Cubrid `demodb` 및 브로커 `SQL_LOG`**: 설치 시 자동 생성되는 `demodb`는 즉시 삭제(`cubrid deletedb demodb`)하고, `cubrid_broker.conf`에서 `SQL_LOG = ON`을 켜 쿼리 이력을 남긴다.

## Mental Models

- **최신 패치 예외 조항의 실무 해석**: 7종 RDBMS 모두 "최신 보안 패치 적용"이 원칙이지만, KISA 가이드는 운영상 즉시 업그레이드가 어려울 때 **"최신은 아니더라도 알려진 보안 취약점이 존재하지 않는 버전"**을 허용한다. 무조건 메이저 업그레이드를 밀어붙이지 말고, 현재 버전의 CVE 목록을 대조해 패치 여부와 영향도 테스트 증적을 남겨라.
- **권한 숫자 기억법 (`600` / `640` / `700` / `750`)**: 파일·디렉터리 권한은 "누가 읽고 실행해야 하는가"로 외우면 헷갈리지 않는다. `other` 비트는 **모든 DB에서 무조건 `0`**이다. PostgreSQL 설정 파일은 `600`, 데이터 디렉터리는 `700`으로 가장 엄격하고, MySQL·Cubrid·SQLite DB·Tibero 설정 파일은 `640`, SQLite 실행 파일은 `750` 이하다.
- **MS-SQL `guest` 예외와 Oracle 리스너 버전 예외**: MS-SQL의 `master`와 `tempdb`는 `guest` 계정이 기본 활성 상태이며 삭제가 불가능하다(SQL Server 2022 기준). Oracle 12c R2부터는 리스너 패스워드 기능 자체가 제거되었다. 자동 점검 스크립트에서 이런 플랫폼 예외를 모르면 오탐으로 시간을 허비한다.
- **로그는 '켜짐'과 '백업 정책'을 함께 본다**: MySQL은 `general_log`가 꺼져 있어도 `slow_query_log`가 켜져 있으면 양호로 인정되지만, MS-SQL과 Oracle은 단순 로그 활성화에 더해 **백업 정책 수립 및 주기적 백업 시행(인터뷰·정책서)**까지 함께 점검한다.

## Anti-patterns

- **가이드 원문 오기를 그대로 복붙하는 실수**: PostgreSQL 로그 활성화 조치란에 `chmod 600` 명령이 잘못 기재된 것처럼 문서 오기가 섞여 있을 수 있다. 실제 조치는 `postgresql.conf`에서 `log_statement = 'ddl'`(또는 `'mod'`/`'all'`)로 변경하고 서비스를 재로드해야 한다. Tibero `$TB_HOME/bin` 역시 가이드의 `chmod -R 640`을 그대로 실행하면 실행 비트(`x`)가 빠져 데몬이 뜨지 않을 수 있으므로, 실무에서는 `other` 권한을 제거한 `750` 적용 후 동작 검증이 필요하다.
- **MySQL 8.0 업그레이드 후 `mysql_native_password` 방치**: 신규 계정은 `caching_sha2_password`로 만들어지지만, 기존 마이그레이션 계정이 SHA-1 기반 `mysql_native_password`로 남아 취약 판정을 받는다.
- **`root` 계정으로 DB 데몬 기동**: 컨테이너나 VM에서 편의를 위해 `mysqld`나 `cub_master`/`cub_broker`를 `root`로 띄우면, DB 취약점이 곧바로 호스트 `root` 탈취로 이어진다.
- **PostgreSQL `listen_addresses = '*'` + `pg_hba.conf` `0.0.0.0/0 trust`**: 클라우드 보안그룹(SG)을 믿고 DB 내부 IP·인증 통제를 풀어두면, 동일 VPC 내 침해된 웹 서버에서 비밀번호 없이 DB 전체에 접속할 수 있다.
- **MS-SQL `sp_configure 'xp_cmdshell', 0` 실행 오류 방치**: `allow updates`가 `1`로 남아 있으면 `xp_cmdshell` 비활성화 자체가 에러로 막힌다. `allow updates`를 먼저 `0`으로 내려야 적용된다.
- **Oracle `PUBLIC`에 위험 패키지 실행 권한 방치**: DBA Role만 회수하고 `UTL_HTTP`, `UTL_TCP`, `UTL_FILE`, `DBMS_LOB` 같은 PL/SQL 패키지의 `PUBLIC EXECUTE` 권한을 남겨두면, 일반 계정이 내부망 SSRF나 서버 파일 읽기에 악용한다.

## Code Examples

### 1. MySQL — 계정·권한·암호화·복잡도 일괄 진단 및 조치
```sql
-- [진단] 계정·인증 플러그인(SHA-256 여부)·GRANT 권한·mysql.user 접근 권한 확인
SELECT host, user, plugin, Grant_priv, Select_priv FROM mysql.user;
SHOW VARIABLES LIKE 'validate_password%';
SHOW VARIABLES LIKE 'general_log%';
SHOW VARIABLES LIKE 'slow_query_log%';
SELECT @@VERSION;

-- [조치] 불필요 계정 제거, GRANT OPTION 회수, SHA-256 인증 전환
DROP USER 'test_user'@'%';
REVOKE GRANT OPTION ON *.* FROM 'app_user'@'10.0.1.%';
ALTER USER 'app_user'@'10.0.1.%' IDENTIFIED WITH caching_sha2_password BY 'Str0ng!Pass#2024';
FLUSH PRIVILEGES;
```
```ini
# /etc/mysql/mysql.conf.d/mysqld.cnf (권한: chmod 640)
[mysqld]
user = mysql
validate_password.length = 8
validate_password.mixed_case_count = 1
validate_password.number_count = 1
validate_password.special_char_count = 1
validate_password.policy = MEDIUM
slow_query_log = 1
slow_query_log_file = /var/log/mysql/slow.log
```

### 2. MS-SQL — `sysadmin`·`guest`·`xp_cmdshell`·레지스트리 프로시저 차단
```sql
-- [진단]
EXEC sp_helpsrvrolemember 'sysadmin';
SELECT name, value FROM sys.configurations WHERE name IN ('xp_cmdshell', 'allow updates');
SELECT object_name(id) AS sp, user_name(uid) AS grantee FROM sysprotects WHERE object_name(id) LIKE '%xp_reg%';

-- [조치]
EXEC sp_droprolemember 'dev_account', 'sysadmin';
USE [AppDB];
REVOKE CONNECT FROM guest;

USE master;
EXEC sp_configure 'allow updates', 0; RECONFIGURE;
EXEC sp_configure 'show advanced options', 1; RECONFIGURE;
EXEC sp_configure 'xp_cmdshell', 0; RECONFIGURE;
REVOKE EXECUTE ON OBJECT::sys.xp_regread FROM public;
REVOKE EXECUTE ON OBJECT::sys.xp_regwrite FROM public;
```

### 3. PostgreSQL — 권한·`public` 스키마·인증·파일 권한·로깅
```sql
-- [진단]
\du
\dn+
SELECT usename, passwd FROM pg_shadow;
SELECT version();

-- [조치]
ALTER ROLE legacy_user WITH NOLOGIN;
ALTER ROLE app_user WITH NOSUPERUSER NOCREATEROLE;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
```
```bash
# postgresql.conf / pg_hba.conf 점검 및 권한 제한
chmod 700 /var/lib/postgresql/16/main
chmod 600 /etc/postgresql/16/main/postgresql.conf /etc/postgresql/16/main/pg_hba.conf
# postgresql.conf: listen_addresses = '10.0.2.10', log_statement = 'ddl'
# pg_hba.conf:     host all app_user 10.0.1.0/24 scram-sha-256
systemctl reload postgresql
```

### 4. Oracle & Tibero — 프로파일·OS 인증 차단·감사/아카이브 모드
```sql
-- [Oracle 진단·조치]
SELECT USERNAME, ACCOUNT_STATUS, PROFILE FROM DBA_USERS WHERE ACCOUNT_STATUS = 'OPEN';
ALTER PROFILE CLOUD1 LIMIT PASSWORD_LIFE_TIME 90 FAILED_LOGIN_ATTEMPTS 3 PASSWORD_VERIFY_FUNCTION VERIFY_FUNCTION;
ALTER SYSTEM SET REMOTE_OS_AUTHENT = FALSE SCOPE = spfile;
ALTER SYSTEM SET OS_ROLES = FALSE SCOPE = spfile;
ALTER SYSTEM SET REMOTE_OS_ROLES = FALSE SCOPE = spfile;
-- $ORACLE_HOME/network/admin/sqlnet.ora -> SQLNET.AUTHENTICATION_SERVICES=(NONE)

-- [Tibero 아카이브 모드 및 감사 설정]
SELECT LOG_MODE FROM V$DATABASE;
-- tbdown && tbboot mount 후:
ALTER DATABASE ARCHIVELOG;
-- $TB_HOME/config/$TB_SID.tip (chmod 640):
-- AUDIT_TRAIL=OS, AUDIT_SYS_OPERATIONS=Y, AUDIT_FILE_DEST=$TB_HOME/audit/audit_trail.log, AUDIT_FILE_SIZE=10M
```

### 5. Cubrid & SQLite — 데모 DB 제거·SQLCipher 암호화·WAL 모드
```bash
# Cubrid
ps -ef | egrep 'cub_master|cub_broker|cub_manager' | egrep -v egrep
cubrid deletedb demodb
chmod 640 $CUBRID/conf/{cm.conf,cm.pass,cmdb.pass,cubrid.conf,cubrid_broker.conf,cubrid_ha.conf}
# cubrid_broker.conf -> SQL_LOG = ON

# SQLite (SQLCipher 4.0+ 적용 및 권한·WAL 설정)
chmod 640 /var/lib/app/enc.db
chown dba:dba $(which sqlite3) && chmod 750 $(which sqlite3)
sqlcipher /var/lib/app/enc.db "PRAGMA key='StrongKey!2024'; PRAGMA journal_mode=WAL;"
```

## Reference Tables

### 7종 RDBMS CCE 점검 항목 수 및 핵심 양호 기준 매트릭스

| DBMS | 총 항목 | 영역별 구성 | 계정·인증 핵심 기준 | 권한·위험기능 핵심 기준 | 파일·디렉터리 권한 기준 | 로그·복구 핵심 기준 |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **MySQL** (2.10) | **9** | 계정(4)·보안(3)·패치/로그(2) | `validate_password.policy` MEDIUM/STRONG, SHA-256+(`caching_sha2_password`) | `Grant_priv='Y'` 최소화, `mysql.user` 일반 접근 차단, `root` 구동 금지 | 설정 파일(`my.cnf`) **640 이하** | `general_log=1` 또는 `slow_query_log=1` |
| **MS-SQL** (2.11) | **8** | 계정(4)·보안(2)·패치/로그(2) | `sa` 패스워드 설정, 불필요 로그인 제거 | `sysadmin` 최소화, 사용자 DB `guest` 비활성, `xp_cmdshell=0`, `xp_reg*` 7종 `public` 회수 | (Windows/SSMS 기반) | 로그인 감사 활성 + 백업 정책·주기적 백업 |
| **PostgreSQL** (2.15) | **11** | 보안(7)·권한(2)·패치/로그(2) | NULL 패스워드 금지(3종8자/2종10자), `scram-sha-256`/`cert`/`pam` | `Superuser`·`Create Role` 제한, `public` 스키마 `PUBLIC` 회수, `listen_addresses`·`pg_hba.conf` IP 제한 | 데이터 디렉터리 **700 이하**, 설정 파일 **600 이하** | `log_statement`가 `'none'` 이외(`ddl`/`mod`/`all`) |
| **Cubrid** (2.16) | **9** | 계정(2)·보안(5)·패치/로그(2) | 2종10자/3종8자, SHA-256+(v9.3.7+ SHA-512) | `is_grantable='YES'` 최소화, `root` 구동 금지, `demodb` 삭제 | 설정 파일 6종 **640 이하** | `cubrid_broker.conf` `SQL_LOG = ON` |
| **SQLite** (2.18) | **6** | 보안(4)·로그/패치(2) | `SQLCipher` 4.0+(SHA-256+) DB 암호화 | 별도 소유자·그룹 지정 | DB 파일 **640 이하**, 실행 파일 **750 이하** | `PRAGMA journal_mode=WAL;` |
| **Tibero** (2.19) | **9** | 계정(3)·접근(3)·옵션(3) | `DBA_PROFILES` 만료(90일)·실패잠금(3회)·검증함수 | `DBA_SYS_PRIVS` 일반 계정 권한 회수 | `$TB_HOME` `o-w`, 설정 파일(`.tip`, `tbdsn.tbr`) **640 이하**, `bin` other 제거 | `AUDIT_TRAIL=OS`, `AUDIT_SYS_OPERATIONS=Y`, `ARCHIVELOG` |
| **Oracle** (2.21) | **12** | 계정(4)·접근(4)·옵션(2)·패치(2) | 기본 계정(`scott`/`dbsnmp` 등) 변경, `DBA_PROFILES` 정책 일치 | `SYSDBA`/`ADMIN_OPTION`·`SYS`/`DBA_%`·`PUBLIC` Role/PLSQL 제거, `OS_ROLES`/`REMOTE_OS_*=FALSE`, `SQLNET.AUTHENTICATION_SERVICES=(NONE)`, 리스너 포트·패스워드(12c R1 이하) | `snmp_rw.ora` **700** | 감사기록 정책 + 백업 정책 수립·적용 |

## Worked Example

**시나리오: 공공 SaaS 운영 PostgreSQL 16 인스턴스 CCE 점검 및 하드닝**

1. **초기 진단에서 발견된 결함 4건**:
   - `\du` 조회 결과 퇴사한 외주 개발자 계정(`ext_dev`)이 `Superuser`로 살아 있었고, `\dn+`에서 `public` 스키마에 `=UC/postgres` 권한이 남아 있었다.
   - `pg_hba.conf`에 VPC 대역 전체(`10.0.0.0/16`)가 `md5`로 열려 있었고, `postgresql.conf` 권한이 `644`, `log_statement`는 기본값 `'none'`이었다.
2. **단계별 하드닝 조치**:
   - **계정·권한**: `DROP USER ext_dev;`로 퇴사자 계정을 삭제하고, 애플리케이션 계정은 `ALTER ROLE app_svc WITH NOSUPERUSER NOCREATEROLE;` 및 `REVOKE ALL ON SCHEMA public FROM PUBLIC;`으로 범위를 묶었다.
   - **인증·네트워크**: `password_encryption = scram-sha-256` 확인 후 앱 계정 비밀번호를 재설정해 `pg_shadow` 해시를 갱신했다. `pg_hba.conf`는 WAS 서브넷(`10.0.10.0/24`)만 `scram-sha-256`으로 허용했다.
   - **파일 권한·로그**: `chmod 700 /var/lib/postgresql/16/main`, `chmod 600 /etc/postgresql/16/main/*.conf`로 조이고, `log_statement = 'ddl'`을 설정해 스키마 변경을 기록하게 했다.
3. **증적 확보**: 조치 전후 `\du`, `\dn+`, `ls -ld`/`ls -al`, `grep -v "^#" pg_hba.conf`, `SHOW log_statement;`, `SELECT version();` 출력과 서비스 영향 검증 결과를 CSAP 3.3.2 취약점 조치완료보고서에 첨부했다.

## Key Takeaways

- RDBMS CCE 64개 항목은 결국 **계정·최소권한·암호화(SHA-256+)·OS/네트워크 격리·감사로그/패치** 5축으로 수렴한다.
- 모든 설정 파일과 데이터 디렉터리에서 **other 권한은 예외 없이 제거(`0`)**해야 하며, PostgreSQL(`600`/`700`)이 가장 엄격한 기준을 요구한다.
- MS-SQL(`xp_cmdshell`, `xp_reg*`), PostgreSQL(`public` 스키마, `pg_hba.conf`), Oracle(`REMOTE_OS_AUTHENT`, `SQLNET.AUTHENTICATION_SERVICES`, `PUBLIC` PL/SQL 패키지)처럼 **엔진 고유의 위험 기본값**을 최우선으로 닫아야 한다.
- SQLite 같은 임베디드 DB도 `SQLCipher 4.0+` 암호화와 `WAL` 모드, 파일 권한(`640`/`750`)으로 CCE 점검 대상이 된다.
- 최신 패치 적용이 당장 불가능한 운영 DB는 알려진 취약점이 없는 버전을 유지하거나, CISO 승인과 대체 통제를 문서화해 CSAP 3.3.2 결함을 예방한다.

## Connects To

- **관련 챕터**: [ch04](ch04-asset-and-risk-management.md)(3.3.2 기술적 취약점 점검 — 연 1회 CCE 점검·조치 보고서), [ch11](ch11-access-control.md)(10장 접근통제 — 계정 관리·특수권한·패스워드 정책·개인정보 접속기록), [ch12](ch12-network-security.md)(11장 네트워크 보안 — DB 망분리·IP 접근통제), [ch13](ch13-data-protection-and-encryption.md)(12장 데이터 보호·암호화 — SHA-256 이상·저장 데이터 암호화), [ch19](ch19-cce-nosql-and-search.md)(NoSQL·검색·시계열 DB CCE 점검).
- **원전 기준**: KISA 「클라우드 취약점 점검 가이드(2024.06)」 2.10 MySQL, 2.11 MS-SQL, 2.15 PostgreSQL, 2.16 Cubrid, 2.18 SQLite, 2.19 Tibero, 2.21 Oracle.
