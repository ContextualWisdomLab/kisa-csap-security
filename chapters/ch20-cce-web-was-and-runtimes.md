# Chapter 20: 클라우드 CCE 취약점 점검 — 웹·WAS·런타임·메시징 (Apache, Nginx, IIS, Tomcat, PHP, RabbitMQ, Node.js)

## Core Idea

웹 서버, WAS, 애플리케이션 런타임, 메시지 브로커는 외부 요청이 클라우드 워크로드로 처음 들어오는 접점이다. KISA 『클라우드 취약점 점검 가이드(2024)』는 이 계층의 7개 기술(Apache 7, Nginx 7, IIS 11, Tomcat 9, PHP 6, RabbitMQ 8, Node.js 7)을 총 **55개 CCE 항목**으로 분해한다. 기술마다 설정 파일 문법은 다르지만, 점검 축은 결국 다섯 가지로 수렴한다. 기본값(경로·계정·매뉴얼·샘플) 제거, 최소 권한 프로세스와 파일 ACL 적용, 경로 탈출과 임의 실행 차단, 오류·헤더 정보 은닉, 그리고 감사 로그 보관과 보안 패치 유지가 그것이다.

실무에서 심사 결함이 반복되는 지점은 의외로 단순하다. Nginx나 Node.js처럼 기본 설정값이 아예 비어 있는 항목을 "기본이 안전하겠지" 하고 방치하거나, 개발 편의를 위해 켜둔 `NODE_ENV=development`, `display_errors = On`, RabbitMQ `guest` 계정을 운영 환경으로 그대로 올리는 경우다. 이 장은 7개 기술의 모든 진단 기준과 수치 임계치, 현장에서 바로 돌릴 수 있는 진단·조치 명령을 한곳에 정리한다.

---

## Frameworks Introduced

### 1. 애플리케이션 접점 5대 방어 축 (5-Pillar Edge Hardening Model)
7개 기술의 55개 CCE 항목을 공통 통제 축으로 묶으면 점검 누락을 줄일 수 있다.

| 방어 축 | 핵심 목표 | 대표 CCE 적용 대상 |
|---|---|---|
| **1. 기본값·공격면 제거** | 설치 직후 생성되는 경로·계정·샘플·불필요 매핑 삭제 | Apache/Nginx `DocumentRoot`/`manual`, IIS `IISSamples`·취약 매핑 9종·WebDAV, Tomcat 기본 계정, RabbitMQ `guest` |
| **2. 프로세스·파일 최소 권한** | 침해 시 루트 권한 상승 및 설정·로그 변조 차단 | Apache/Nginx/Node 비-root 실행(`nologin`), Tomcat `600`/`644`/`755`, IIS `Everyone` 제거, RabbitMQ `o-w`/`640`, Node 로그 `750`/`640` |
| **3. 실행·경로·용량 경계 통제** | LFI/RFI, 웹쉘 실행, 대용량 DoS 차단 | Apache `LimitRequestBody`·`FollowSymLinks`, Nginx `client_max_body_size`·`disable_symlinks`, IIS `enableParentPaths`·`SSIEnableCmdDirective`, PHP `open_basedir`·`allow_url_fopen`·`disable_functions` |
| **4. 정보 노출 억제** | 배너·스택 트레이스·디렉터리 목록 차단 | 전 웹/WAS 디렉터리 리스팅 차단, Tomcat/Node 5대 에러코드(`400,401,403,404,500`) 일원화, PHP `display_errors`/`expose_php`, Node `x-powered-by` |
| **5. 전송 보호·로깅·패치** | 스니핑 방지, 사고 추적성 확보, 알려진 CVE 제거 | RabbitMQ IP 제한·TLS·로깅, Node `morgan('combined')`·1~2년 보관/백업, Tomcat 로그 백업, 전 기술 보안 패치 |

### 2. 계층별 파일 권한 임계치 매트릭스
CCE 점검에서 파일 권한은 단 한 비트라도 초과하면 즉시 취약으로 판정한다.

- **자격증명·WAS 핵심 설정(`600`)**: Tomcat `tomcat-users.xml`, `*.xml`, `*.properties`, `*.policy`
- **메시징·앱 로그 및 브로커 설정(`640` / `750`)**: RabbitMQ 설정 파일(`640`), Node.js 로그 파일(`640`), Node.js 로그 디렉터리(`750`)
- **WAS 소스 파일(`644`)**: Tomcat `appBase` 하위 소스 파일(`644`)
- **WAS 홈 디렉터리(`755`)**: Tomcat `webapps` 등 홈·관리 디렉터리(`755` 이하)
- **Other 쓰기 금지(`o-w`)**: RabbitMQ Mnesia DB 디렉터리 및 데이터 파일, IIS 홈 디렉터리 내 CGI/스크립트(`Everyone` 제거)

---

## Key Concepts

- **DocumentRoot 분리 (Apache / Nginx)**: 설치 기본 경로(`/var/www/html`, `htdocs`) 대신 서비스 전용 경로로 분리해 시스템 구조 추측과 기본 파일 노출을 막는다.
- **심볼릭 링크·상위 경로 차단**: Apache `Options -FollowSymLinks`(및 `Alias` 제한), Nginx `disable_symlinks on;`, IIS `enableParentPaths="false"`와 바로가기 파일 제거, PHP `open_basedir`로 웹 루트 이탈을 봉쇄한다.
- **요청 크기 상한(DoS 방어)**: Apache `LimitRequestBody`, Nginx `client_max_body_size`, IIS `maxAllowedContentLength`(요청 필터링) 및 ASP 응답 버퍼링/최대 요청 엔터티 본문 제한으로 대용량 업로드·다운로드 고갈 공격을 막는다.
- **IIS 취약 스크립트 매핑 9종 & 레지스트리 방어**: 버퍼 오버플로 이력이 있는 `.htr`, `.idc`, `.stm`, `.shtm`, `.shtml`, `.printer`, `.htw`, `.ida`, `.idq` 매핑을 제거한다. 여기에 `SSIEnableCmdDirective = 0`과 `DisableWebDAV = 1`로 쉘 호출 및 인증 우회를 막는다.
- **Tomcat 관리자 콘솔 & 패스워드 복잡도**: `tomcat-users.xml`에서 `manager-gui`/`manager-script`/`manager-jmx`/`manager-status` 역할이 열려 있으면 기본 계정명(`admin`, `tomcat`)과 기본 암호(`must-be-changed`)를 제거하고, 암호화 저장 또는 **3종 조합 8자리 이상 / 2종 조합 10자리 이상**을 적용한다.
- **PHP 런타임 샌드박싱**: `display_errors = Off`, `expose_php = Off`, `allow_url_fopen = Off`로 정보 노출과 RFI를 막고, `disable_functions`에 쉘 실행 함수(`exec`, `system`, `shell_exec`, `passthru`, `proc_open`, `popen`, `curl_exec`, `curl_multi_exec`, `parse_ini_file`, `show_source`)를 묶는다. `open_basedir`는 여러 경로를 콜론(`:`)으로 구분하며, 끝에 `/`를 붙이면 해당 디렉터리만, 빼면 하위 디렉터리까지 허용한다.
- **RabbitMQ Mnesia & TLS**: Erlang 내장 Mnesia DB 파일에 계정·암호·권한이 담기므로 `other` 쓰기 권한을 제거한다. `guest` 계정은 로컬 전용 기본값에 기대지 말고 아예 삭제하며, Producer 연동 시 TLS를 활성화해 평문 스니핑을 차단한다.
- **Node.js 운영 모드 & 감사 로그 규격**: 비-root 전용 계정 구동과 `NODE_ENV=production`을 동시에 만족해야 양호다. Express `morgan`은 `combined`(또는 `default`) 포맷을 써야 공격자 IP·도구·경로 추적이 가능하며, 개인정보 처리시스템이면 **1년 이상**(5만 명 이상 또는 민감정보 **2년 이상**) 보관·월 1회 이상 점검·별도 저장소 상시 백업을 맞춘다.

---

## Mental Models

### 1. "명시적 선언 원칙" (Explicit Over Implicit)
Nginx의 `autoindex`, `client_max_body_size`, `disable_symlinks`는 설정 파일에 적혀 있지 않으면 KISA CCE 진단 스크립트가 **"설정값 미존재 = 취약"**으로 판정한다. Nginx 기본값이 `autoindex off`이고 `client_max_body_size 1m`이더라도 설정 파일에 명시하지 않으면 심사에서 불필요한 소명이 발생한다. 운영 설정은 기본값에 기대지 말고 반드시 파일에 명시해 두는 편이 안전하다.

### 2. "기본값 삭제 → 권한 축소 → 경계 봉쇄" 3단계 점검 순서
웹·WAS·런타임 하드닝을 진행할 때 설정 항목을 무작정 위에서 아래로 고치면 서비스 장애가 나기 쉽다. 먼저 불필요한 것(기본 웹사이트, `manual`, `IISSamples`, `guest` 계정, 미사용 스크립트 매핑)을 지워 점검 대상을 줄인다. 그다음 프로세스 실행 계정과 파일 권한(`600`/`640`/`750`/`755`)을 좁히고, 마지막에 용량 제한·`open_basedir`·`disable_functions`·TLS처럼 앱 동작에 영향을 주는 경계 설정을 스테이징 검증 후 반영한다.

### 3. 가이드 원문 오탈자 방어 (실무 검증 습관)
KISA 2024 가이드 원문에는 일부 편집 오탈자가 섞여 있다. 그대로 복사하면 설정이 깨지거나 반대로 적용된다.
- **Nginx `웹 서비스 영역의 분리` & IIS `디렉터리 리스팅 제거`**: 원문 표의 양호/취약 칸이 서로 바뀌어 인쇄되어 있다. 실제 기준은 **기본 DocumentRoot 미사용 = 양호**, **디렉터리 리스팅 비활성화 = 양호**다.
- **PHP `외부 URL 파일 인클루드 비활성화`**: 조치 예시에 `expose_php = Off`가 잘못 복붙되어 있다. 실제 조치값은 `allow_url_fopen = Off`(실무에서는 `allow_url_include = Off` 병행)다.
- **명령·키 이름 오타**: Nginx `clien_max_body_size` → `client_max_body_size`, IIS `enableParenPaths` → `enableParentPaths`, `notListedlsapisAllowed` → `notListedIsapisAllowed`, Node.js `chown nodeLnode` / `chown 750` → `chown node:node` / `chmod 750`.

---

## Anti-patterns

- **개발 플래그의 운영 유입**: `NODE_ENV=development`나 `display_errors = On`을 디버깅용으로 켠 뒤 끄지 않아 스택 트레이스·내부 경로·DB 구조가 HTTP 응답에 그대로 노출된다.
- **컨테이너/호스트 내 `root` 웹 프로세스 구동**: 80/443 포트를 바인딩하려고 Apache·Nginx·Node.js를 `root`로 띄워두면 웹 앱 취약점 하나가 곧장 시스템 권한 탈취로 번진다. 전용 계정으로 실행하고 `/etc/passwd` 쉘을 `/sbin/nologin`으로 잠가야 한다.
- **부분 에러 페이지 처리**: `404`와 `500`만 커스텀 페이지로 막고 `400`, `401`, `403`을 기본 에러 화면으로 두어 Tomcat·Node 버전 배너가 새어 나간다. 필수 5종(`400, 401, 403, 404, 500`)을 모두 일원화하거나 로그인 페이지로 리다이렉트해야 양호다.
- **RabbitMQ `guest` 계정 비밀번호만 변경**: `guest` 계정의 암호만 바꾸고 남겨두면 "guest 계정이 존재하는 경우 = 취약" 기준에 걸린다. 전용 관리자 계정을 만든 뒤 `guest`는 삭제해야 한다.
- **로그 포맷 축약(`dev`/`tiny`) 사용**: Node.js `morgan('dev')`나 `morgan('tiny')`를 운영에 쓰면 원격 IP와 User-Agent가 빠져 침해사고 역추적이 불가능해진다.

---

## Code Examples

### 1. Apache & Nginx 핵심 하드닝 설정
```apache
# /etc/apache2/apache2.conf (또는 sites-available/*.conf)
DocumentRoot /srv/web/app_public
<Directory /srv/web/app_public>
    Options -Indexes -FollowSymLinks
    AllowOverride None
    Require all granted
    LimitRequestBody 10485760
</Directory>
```
```bash
# Apache 프로세스 비-root 계정 확인 및 nologin 처리
grep -E "APACHE_RUN_USER|APACHE_RUN_GROUP" /etc/apache2/envvars
ps -ef | grep -E "apache2|httpd" | grep -v grep
usermod -s /sbin/nologin www-data
rm -rf /usr/share/apache2/manual
```
```nginx
# /etc/nginx/nginx.conf
user nginx;
http {
    server_tokens off;
    disable_symlinks on;
    client_max_body_size 10m;
    autoindex off;

    server {
        root /srv/web/app_public;
    }
}
```

### 2. Tomcat 권한·에러페이지·계정 점검 및 조치
```bash
# 1) 기본 계정·역할 확인 및 권한 통제
grep -E "<user username=|roles=" $CATALINA_HOME/conf/tomcat-users.xml
chown -R tomcat:tomcat $CATALINA_HOME
chmod 600 $CATALINA_HOME/conf/tomcat-users.xml \
          $CATALINA_HOME/conf/*.xml \
          $CATALINA_HOME/conf/*.properties \
          $CATALINA_HOME/conf/*.policy
chmod 755 $CATALINA_HOME/webapps
find $CATALINA_HOME/webapps -type f -exec chmod 644 {} +
```
```xml
<!-- $CATALINA_HOME/conf/web.xml : 디렉터리 리스팅 차단 및 5대 에러코드 일원화 -->
<init-param>
    <param-name>listings</param-name>
    <param-value>false</param-value>
</init-param>

<error-page><error-code>400</error-code><location>/error/common.html</location></error-page>
<error-page><error-code>401</error-code><location>/error/common.html</location></error-page>
<error-page><error-code>403</error-code><location>/error/common.html</location></error-page>
<error-page><error-code>404</error-code><location>/error/common.html</location></error-page>
<error-page><error-code>500</error-code><location>/error/common.html</location></error-page>
```

### 3. PHP `php.ini` 보안 설정 일괄 적용
```ini
; /etc/php/8.2/fpm/php.ini
display_errors = Off
expose_php = Off
allow_url_fopen = Off
allow_url_include = Off
disable_functions = exec,passthru,shell_exec,system,proc_open,popen,curl_exec,curl_multi_exec,parse_ini_file,show_source,phpinfo
open_basedir = /srv/web/app_public:/tmp/php_uploads
```

### 4. RabbitMQ 계정·권한·로그 진단 및 조치
```bash
# guest 제거 및 불필요 계정/태그 정리
rabbitmqctl list_users
rabbitmqctl delete_user guest
rabbitmqctl set_user_tags app_user ""

# Mnesia DB other 쓰기 제거 및 설정 파일 640 적용
chmod -R o-w /var/lib/rabbitmq/mnesia
chmod 640 /etc/rabbitmq/rabbitmq.conf /etc/rabbitmq/rabbitmq-env.conf

# 로깅 및 버전 확인
rabbitmqctl report | grep -i logger
rabbitmqctl status | grep -i "RabbitMQ version"
```

### 5. Node.js(Express) 운영 하드닝 및 감사 로그 설정
```javascript
// app.js
const fs = require('fs');
const path = require('path');
const express = require('express');
const morgan = require('morgan');

const app = express();
app.disable('x-powered-by'); // 헤더 정보 노출 방지

const accessLogStream = fs.createWriteStream(
  path.join('/var/log/nodeapp', 'app.log'),
  { flags: 'a' }
);
app.use(morgan('combined', { stream: accessLogStream }));

// 400, 401, 403, 404, 500 일원화 에러 핸들러
app.use((err, req, res, next) => {
  const code = [400, 401, 403, 404, 500].includes(err.status) ? err.status : 500;
  res.status(code).sendFile(path.join(__dirname, 'views', 'error.html'));
});
```
```bash
# 전용 계정 실행, production 모드, 로그 디렉터리(750)/파일(640) 권한 적용
export NODE_ENV=production
chown -R node:node /var/log/nodeapp
chmod 750 /var/log/nodeapp
chmod 640 /var/log/nodeapp/*.log
```

### 6. IIS PowerShell 빠른 점검 스니펫
```powershell
# 취약 스크립트 매핑·CGI 제한·상위 경로·레지스트리(SSI/WebDAV) 일괄 확인
Get-WebHandler | Where-Object { $_.Path -match "\.(htr|idc|stm|shtm|shtml|printer|htw|ida|idq)$" }
Get-WebConfigurationProperty -Filter "system.webServer/security/isapiCgiRestriction" -Name notListedIsapisAllowed,notListedCgisAllowed
Get-WebConfigurationProperty -Filter "system.webServer/asp" -Name enableParentPaths
Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\W3SVC\Parameters" -Name SSIEnableCmdDirective,DisableWebDAV -ErrorAction SilentlyContinue
```

---

## Reference Tables

### 기술별 CCE 항목 수 및 핵심 양호 기준 요약

| 기술 (절 번호) | 영역 및 항목 수 | 핵심 양호(Pass) 기준 |
|---|---|---|
| **Apache (2.22)** | 보안 설정(4), 접근 관리(2), 패치(1) — **7개** | `DocumentRoot` 기본값(`/var/www/html`) 미사용 / `manual` 디렉터리·설정 제거 / `FollowSymLinks`·`Alias` 제한 / `LimitRequestBody` 설정 / `Indexes` 제거 / 비-root 계정(`nologin`) 구동 / 최신 보안 패치(`apache2 -v`) |
| **Nginx (2.23)** | 보안 설정(4), 접근 관리(2), 패치(1) — **7개** | 기본 `root`(`/var/www/html`) 미사용 / `*.old`·`*.bak`·테스트·매뉴얼 파일 삭제 / `disable_symlinks on;` 명시 / `client_max_body_size` 명시 / `autoindex off;` 명시 / 비-root `user` + `nologin` / 최신 보안 패치(`nginx -v`) |
| **IIS (2.24)** | 보안 설정(9), 접근 관리(2) — **11개** | 불필요 웹사이트 중지·제거 / `IISSamples`·`IISHelp` 미존재(IIS 7.0+ 양호) / `notListedIsapisAllowed`·`notListedCgisAllowed` `false` / 홈 디렉터리 링크 파일 제거 / ASP 버퍼·엔터티 및 요청 필터링 최대 콘텐츠 길이 제한 / 홈 하위 파일 `Everyone` 제거 / 취약 매핑 9종(`.htr .idc .stm .shtm .shtml .printer .htw .ida .idq`) 제거 / `SSIEnableCmdDirective=0`(IIS 5.0+ 미존재 양호) / `DisableWebDAV=1` 또는 WebDAV 금지 / 디렉터리 리스팅 비활성화 / `enableParentPaths=false`(가이드 표기: IIS 관리자 → 해당 웹 사이트 → ASP → 부모 경로 사용) |
| **Tomcat (2.25)** | 계정(2), 보안 설정(5), 패치·로그(2) — **9개** | 기본 관리자 계정명 변경 또는 관리자 페이지 비활성화 / 패스워드 암호화 또는 복잡도(3종 8자+·2종 10자+) / `tomcat-users.xml` `600` 이하 / `webapps` 등 홈 디렉터리 `755` 이하 / WAS 전용 계정 소유 + 설정 파일 `600`·소스 파일 `644` / `web.xml` `listings=false` / `400,401,403,404,500` 일원화 에러 페이지(또는 로그인 리다이렉트) / 로그 관리 및 주기 백업 / 최신 패치(`bin/version.sh`) |
| **PHP (2.30)** | 보안 설정(5), 패치(1) — **6개** | `display_errors = Off` / `expose_php = Off` / `allow_url_fopen = Off` / `disable_functions`에 위험 함수 지정 / `open_basedir` 경로 지정 / 최신 패치(`php -v`) |
| **RabbitMQ (2.31)** | 보안 설정(4), 파일 권한(2), 패치·로그(2) — **8개** | `guest` 계정 삭제 / 불필요 계정·태그 제거 / 인가 IP만 접속 허용 / SSL(TLS) 활성화 / Mnesia 디렉터리·파일 `other` 쓰기 제거(`o-w`) / 설정 파일 `640` 이하(`other` 쓰기 제거) / 로그 활성화(`log.file = false` 금지) / 최신 패치(`rabbitmqctl status`) |
| **Node.js (2.32)** | 보안 설정(4), 로그·패치(3) — **7개** | 비-root 전용 계정 구동 + `NODE_ENV=production` / 헤더 정보 노출 방지(`x-powered-by` 제거) / `400,401,403,404,500` 일원화 오류 페이지 / 로그 소유자 `node`, 디렉터리 `750`·파일 `640` 이하 / `morgan` `combined`(또는 `default`) 포맷 / 로그 보관 주기(개인정보 1년+, 5만 명+·민감 2년+, 월 1회 점검, 별도 저장소 상시 백업) / 최신 패치(`node -v`) |

---

## Worked Example

**시나리오**: 공공기관 대상 SaaS API 서버가 `Nginx(리버스 프록시) → Node.js(Express API) → RabbitMQ(비동기 작업 큐)` 3단 구성으로 배포되어 있다. 연 1회 정기 CSAP 취약점 점검(3.3.2) 전날 사전 점검을 수행한다.

1. **사전 진단 실행 (발견된 결함 5건)**
   - Nginx: `nginx.conf`에 `autoindex`와 `disable_symlinks`, `client_max_body_size` 지시자가 아예 빠져 있고, 기본 `server` 블록의 `root /var/www/html`이 남아 있다.
   - Node.js: systemd 서비스가 `User=root`로 실행 중이며 `NODE_ENV` 환경 변수가 설정되지 않았다. `/var/log/nodeapp` 권한이 `755`, 로그 파일이 `644`로 열려 있고 `morgan('dev')`를 쓰고 있다.
   - RabbitMQ: `rabbitmqctl list_users` 결과 `guest [administrator]` 계정이 남아 있으며, AMQP 5672 평문 포트만 열려 있다.
2. **단계별 조치**
   - **Nginx**: `root /srv/web/saas_public`으로 분리하고 `disable_symlinks on;`, `autoindex off;`, `client_max_body_size 10m;`를 `http` 블록에 명시한 뒤 `nginx -t && systemctl reload nginx`로 검증한다.
   - **Node.js**: 전용 `node` 계정(`/sbin/nologin`)을 생성하고 systemd unit에 `User=node`, `Environment=NODE_ENV=production`을 넣는다. `app.js`에 `app.disable('x-powered-by')`와 `morgan('combined')`, 5대 에러코드 일원화 핸들러를 반영한 뒤 `/var/log/nodeapp`을 `750`, 로그 파일을 `640`, 소유자를 `node:node`로 잠근다.
   - **RabbitMQ**: 전용 관리·앱 계정을 생성한 뒤 `rabbitmqctl delete_user guest`로 기본 계정을 지운다. `rabbitmq.conf`에 TLS(5671)와 인가 IP 대역을 적용하고 `chmod 640 /etc/rabbitmq/rabbitmq.conf`, `chmod -R o-w /var/lib/rabbitmq/mnesia`를 적용한다.
3. **증적 채증 (CSAP 심사 제출용)**
   - 각 설정 파일 원문(`nginx.conf`, `app.js`, `rabbitmq.conf`), `ps -ef` 프로세스 소유자 출력, `stat -c "%a %U:%G"` 권한 출력, `rabbitmqctl list_users` 결과, 버전 조회(`nginx -v`, `node -v`, `rabbitmqctl status`) 출력을 날짜·호스트명과 함께 저장해 취약점 조치 완료 보고서에 첨부한다.

---

## Key Takeaways

- **기본값 미기재도 취약이다**: Nginx(`autoindex`, `disable_symlinks`, `client_max_body_size`)와 Node.js(`NODE_ENV=production`)는 암묵적 기본값에 기대지 말고 설정 파일·환경 변수에 명시해야 CCE를 통과한다.
- **권한 숫자를 계층별로 외워라**: Tomcat 설정·패스워드 `600` / 소스 `644` / 홈 `755`, RabbitMQ 설정 `640` / Mnesia `o-w`, Node.js 로그 디렉터리 `750` / 로그 파일 `640`이 정확한 합격선이다.
- **5대 에러코드(`400, 401, 403, 404, 500`) 일원화는 WAS·런타임 공통 기준이다**: Tomcat과 Node.js 모두 5개 코드를 일원화 페이지 또는 로그인 리다이렉트로 묶어야 정보 노출 항목을 통과한다.
- **최신 패치의 현실적 예외를 활용하라**: 모든 7개 기술의 패치 항목은 최신 버전 권고가 원칙이지만, 운영상 업그레이드가 어려울 때 **알려진 보안 취약점이 없는 안정 버전**을 쓰면 양호로 인정한다(단, 영향도 테스트 근거 필수).
- **개인정보 처리 Node.js 서비스는 법정 로깅 주기를 묶어 검증하라**: `morgan('combined')` 설정에서 끝나지 않고 1년(5만 명+·민감 2년) 보관, 월 1회 점검, 별도 저장소 상시 백업까지 정책과 운영 증적이 맞아야 한다.

---

## Connects To

- [ch04](ch04-asset-and-risk-management.md) — `3.3.2` 연 1회 이상 CCE·CVE 취약점 점검 및 조치·재점검 절차의 웹·WAS·런타임 세부 기준
- [ch10](ch10-virtualization-security.md) — `9.1.5` 공개서버 보안 설정과 외부 접점 웹·WAS 계층 하드닝 연계
- [ch11](ch11-access-control.md) — `10.1.2` 개인정보 접속기록 1~2년 보관·월 1회 점검, `10.3.2` 패스워드 복잡도 기준(3종 8자리 / 2종 10자리)
- [ch12](ch12-network-security.md) — `11.1.4` 전송 구간 TLS 암호화(RabbitMQ SSL/TLS) 및 `11.1.5` DMZ·관리망 접속 IP 제한
- [ch14](ch14-system-development-and-acquisition.md) — `13.1` 시큐어코딩·에러 처리 및 `13.2` 개발(`development`)·운영(`production`) 환경 분리
