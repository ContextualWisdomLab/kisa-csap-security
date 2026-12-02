# Chapter 21: 클라우드 CCE 취약점 점검 — 컨테이너·오케스트레이션 (Docker, Kubernetes Master/Worker)

## Core Idea

컨테이너와 쿠버네티스 환경에서는 호스트 커널을 공유하기 때문에 설정 실수 하나가 개별 파드 침해를 넘어 클러스터 전체 장악으로 번진다. KISA 『클라우드 취약점 점검 가이드(2024)』는 이 계층을 **Docker 32개**, **Kubernetes Master 17개**, **Kubernetes Worker 7개**로 총 **56개 CCE 항목**에 걸쳐 점검한다.

전체 56개 항목의 핵심 구조는 명확하다. **호스트 경계(커널·감사·소켓·파일 권한) → 컨트롤 플레인 인증·인가·암호화(API Server, Controller Manager, etcd) → 런타임 격리(PSA/PSS, 네임스페이스 분리, Kubelet 보호)**로 이어지는 3중 방어선이다. 특히 Docker의 `docker` 그룹·`/var/run/docker.sock` 권한, Kubernetes의 `--anonymous-auth=false`, `--authorization-mode=Node,RBAC`, `etcd` 저장 암호화(`aescbc` 이상), `PodSecurityAdmission(restricted)`, Kubelet `--read-only-port=0`과 `--protect-kernel-defaults=true`는 CSAP 기술 점검에서 가장 먼저 확인하는 핵심 통과선이다.

---

## Frameworks Introduced

### 1. 컨테이너·쿠버네티스 3중 격리 모델 (Host → Control Plane → Workload)
56개 항목을 운영 책임 계층별로 나누면 진단 자동화와 장애 없는 점진적 적용이 쉬워진다.

| 계층 | 주요 구성요소 | 핵심 통제 목표 | CCE 비중 |
|---|---|---|---|
| **1. 호스트 & 런타임 데몬** | Linux Host, `auditd`, Docker Daemon, Kubelet | `docker` 그룹 최소화, 6대 파일 `auditd` 감시, 설정/소켓/PKI 파일 권한 잠금(`600`/`644`/`660`/`700`/`755`), `--protect-kernel-defaults=true` | Docker 24개 + K8s Master 3개 + K8s Worker 6개 |
| **2. 컨트롤 플레인 & 저장소** | `kube-apiserver`, `kube-controller-manager`, `kube-scheduler`, `etcd` | 비인증·정적 토큰 차단, `AlwaysAllow` 금지, 로컬 바인딩(`127.0.0.1`), 컴포넌트 간 상호 TLS(mTLS), `etcd` 저장 암호화(`aescbc`+), 감사 로그 5대 플래그 | K8s Master 12개 |
| **3. 이미지 & 워크로드 런타임** | Dockerfile, Container Runtime, PSA/PSS | 비-root 실행(`USER`/`runAsNonRoot`), `DOCKER_CONTENT_TRUST=1`, `no-new-privileges`, `capabilities.drop=["ALL"]`, `seccompProfile`, `hostNetwork`/`hostPID`/`hostIPC` 금지, `pids-limit`, `docker0`·SSH·1024 미만 포트 차단 | Docker 8개 + K8s Master 2개 (+ 패치 3개) |

### 2. Docker & Kubernetes 파일 소유권·권한 기준표
파일 권한 항목만 모아도 Docker 12개, K8s Master 3개, K8s Worker 2개로 총 **17개 CCE 항목**을 차지한다.

| 대상 파일 / 디렉터리 | 소유자:그룹 | 허용 권한 (이하) | 비고 |
|---|---|---|---|
| `docker.service`, `docker.socket`, `/etc/docker/daemon.json`, `/etc/default/docker` (`/etc/sysconfig/docker`) | `root:root` | `644` | 파일 미존재 시 N/A |
| `/etc/docker` | `root:root` | `755` | TLS 인증서·키 보관 |
| `/var/run/docker.sock` (`/run/docker.sock`) | `root:docker` (또는 `root:root`) | `660` | 도커 API 소켓 |
| K8s Master 설정 7종 (`kube-apiserver.yaml`, `kube-controller-manager.yaml`, `kube-scheduler.yaml`, `etcd.yaml`, `admin.conf`, `scheduler.conf`, `controller-manager.conf`) | `root:root` | `644` | `/etc/kubernetes/manifests/` 및 `/etc/kubernetes/` |
| K8s PKI 인증서 (`/etc/kubernetes/pki/*.crt`) | `root:root` | `644` | 공개 인증서 |
| K8s PKI 개인키 (`/etc/kubernetes/pki/*.key`, Hardway `*.pem`) | `root:root` | `600` | 개인키 유출 차단 |
| `etcd` 데이터 디렉터리 (`/var/lib/etcd`) | `root:root` (또는 전용 계정) | `700` | 클러스터 전체 상태·Secret 저장 |
| K8s Worker 설정 3종 (`kubelet.conf`, `10-kubeadm.conf`, `/var/lib/kubelet/config.yaml`) 및 인증서 | `root:root` | `644` | 워커 노드 무결성 보호 |

---

## Key Concepts

- **Docker `docker` 그룹 = 실질적 `root` 권한**: `docker` 그룹(또는 `dockerroot`)에 속한 사용자는 호스트 루트(`/`)를 마운트한 컨테이너를 띄워 호스트 전체를 장악할 수 있다. 불필요한 사용자를 `/etc/group`에서 즉시 제거해야 한다.
- **Docker 6대 `auditd` 감시 대상**: `/usr/bin/docker`, `/var/lib/docker`, `/etc/docker`, `/lib/systemd/system/docker.service`, `/lib/systemd/system/docker.socket`, `/etc/default/docker` 6곳에 `audit.rules`를 등록하고 `auditctl -l`로 활성 상태를 증명해야 한다.
- **컨테이너 네트워크·프로세스 봉쇄(`--icc=false`, `--pids-limit`, `--userns`)**: 기본 브리지 `docker0`는 필터링이 없어 ARP Spoofing·MAC Flooding에 취약하다. `--icc=false`와 사용자 정의 네트워크(`docker network create`)로 격리하고, `--pids-limit`(0·-1 금지)로 포크 폭탄을 막으며, `--userns=host`를 금지해 호스트 사용자 네임스페이스 공유를 차단한다.
- **Docker 콘텐츠 신뢰성(`DOCKER_CONTENT_TRUST=1`) & `no-new-privileges`**: 레지스트리 이미지 변조를 막기 위해 `DOCKER_CONTENT_TRUST=1`을 전역 쉘(`/etc/bash.bashrc` 또는 `/etc/bashrc`)에 선언하고, 런타임에는 `--security-opt=no-new-privileges`로 `setuid` 기반 권한 상승을 막는다.
- **K8s API Server 인증·인가·감사 3종 세트**: `--anonymous-auth=false` + `--service-account-lookup=true`로 익명·폐기 토큰을 막고, 정적 평문 토큰 파일(`--token-auth-file`)을 삭제한다. `--authorization-mode`에서는 `AlwaysAllow`를 배제하고 `Node,RBAC`를 쓰며, 감사 로그 5대 플래그(`--audit-log-path`, `--audit-policy-file`, `--audit-log-maxage`, `--audit-log-maxbackup`, `--audit-log-maxsize`)를 모두 활성화한다.
- **Admission Control & PSA/PSS 전환 (K8s 1.25+)**: `AlwaysAdmit`을 제거하고 `AlwaysPullImages`, `NodeRestriction`, `SecurityContextDeny`, `EventRateLimit`을 활성화한다(`NamespaceLifecycle` 비활성화 금지). Kubernetes 1.25부터 `PodSecurityPolicy`가 폐지되었으므로 내장 **PodSecurityAdmission(PSA)**으로 네임스페이스에 `pod-security.kubernetes.io/enforce=restricted`와 `warn=restricted`를 부여해야 한다.
- **etcd 저장 암호화(`aescbc`+) & 상호 TLS**: `kube-apiserver`의 `--encryption-provider-config`에 `aescbc` 이상의 암호화 제공자를 설정해 Secret 평문 저장을 차단한다. `etcd` 자체는 `--client-cert-auth=true`, `--peer-client-cert-auth=true`, `--auto-tls=false`, `--peer-auto-tls=false`, `--trusted-ca-file`로 자체 서명 인증서와 평문 접근을 봉쇄한다.
- **Kubelet 4대 방어선**: `--anonymous-auth=false`, `--read-only-port=0`(10255 평문 읽기 포트 차단), `--authorization-mode=Webhook`(`AlwaysAllow` 금지), `--protect-kernel-defaults=true`(OS 커널 파라미터 불일치 시 실행 차단)를 적용하고, `--hostname-override`는 제거해 TLS 인증서·노드 신원 위조를 막는다.

---

## Mental Models

### 1. "ps 출력 vs 설정 파일" 이중 검증 습관
Docker가 `/etc/docker/daemon.json`을 쓰면 `ps -ef | grep dockerd`에 `--icc=false`나 `--authorization-plugin`이 나타나지 않는다. 반대로 Kubernetes Worker도 systemd drop-in(`10-kubeadm.conf`)과 `/var/lib/kubelet/config.yaml` 두 곳에 설정이 나뉘어 들어간다. 한쪽만 보고 취약 판정을 내리거나 조치를 빠뜨리지 말고, 반드시 **실행 프로세스 인자 + JSON/YAML 설정 파일 + 런타임 조회 명령(`docker inspect`, `docker network inspect`, `docker plugin ls`)**을 교차 확인하라.

### 2. "클러스터 제어권 = etcd + PKI 개인키" 등가 법칙
`kube-apiserver`에 아무리 엄격한 RBAC를 걸어두어도 `/var/lib/etcd`가 `755`로 열려 있거나 `/etc/kubernetes/pki/*.key`가 `644`로 읽히면 공격자는 API Server를 통째로 우회해 클러스터 관리자 인증서를 위조하거나 모든 Secret을 읽어낸다. K8s Master 점검에서는 API 플래그보다 **파일 권한(`600`/`644`/`700`)과 `etcd` 암호화·mTLS**를 먼저 잠그는 편이 피해 반경을 가장 빠르게 줄인다.

### 3. 가이드 원문 오탈자 방어 (복붙 사고 예방)
KISA 2024 가이드의 컨테이너·K8s 절에도 그대로 치면 장애나 오작동을 부르는 오탈자가 여러 곳 있다.
- **Docker `--icc` 조치 예시**: 원문 `dockerd --icc=true`는 오타다. 실제 양호 값은 **`--icc=false`**다.
- **K8s 플래그 철자**: `--anonynous-auth` → `--anonymous-auth`, `--auditlog-path` → `--audit-log-path`, `--perr-client-cert-auth` → `--peer-client-cert-auth`, `--trusted-ca-fiile` → `--trusted-ca-file`, `--read-only-prot=0` → `--read-only-port=0`, `AlwaysAdmin` → `AlwaysAdmit`, `ReuntimeDefault` → `RuntimeDefault`, `TLS_ECDSA_WITH_AED_128_GCM_SHA256` → `TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256`.
- **K8s Worker 진단 복사 오타**: `Kubelet 권한 제어` 조치 예시에 `authorization-mode` 대신 `anonymous-auth` 줄이 잘못 복붙되어 있고, `Kernel 파라미터 설정` 진단 예시에 `grep "authorization-mode"`가 잘못 들어가 있다. 실제 점검·조치 키는 `--authorization-mode=Webhook`과 `--protect-kernel-defaults=true`(`protectKernelDefaults: true`)다.

---

## Anti-patterns

- **컨테이너 내부에 `sshd` 설치**: 로그 확인이나 디버깅을 이유로 컨테이너 이미지에 SSH 데몬을 넣어두면 키·암호가 이미지 레이어에 박히거나 볼륨에 노출된다. 컨테이너 접속은 `docker exec`·`kubectl exec`로 일원화하고 `sshd`를 제거해야 한다.
- **Privileged 포트(<1024) 직접 매핑 & `root` 실행**: 컨테이너를 `-p 80:80`이나 `USER root` 상태로 띄우면 취약점 악용 시 호스트 권한 상승 경로가 열린다. 비-root `USER`와 1024 이상 포트(예: `8080`)를 쓰고 앞단 로드밸런서·Ingress에서 80/443을 종단하라.
- **Scheduler·Controller Manager `0.0.0.0` 바인딩**: `--bind-address`를 비워두거나 `0.0.0.0`/`::`로 열면 내부 제어용 메트릭·헬스 API가 클러스터 외부 네트워크에 노출된다. 반드시 `127.0.0.1`에 묶어야 한다.
- **`PodSecurityPolicy`만 믿고 PSA 미적용**: K8s 1.25 이상에서는 PSP 플래그가 동작하지 않거나 API Server 기동 실패를 부른다. 네임스페이스별 PSA 레이블(`enforce=restricted`)과 Pod `securityContext` 5대 속성을 함께 적용해야 양호다.
- **`hostNetwork`·`hostPID`·`hostIPC` 관성적 허용**: 모니터링 에이전트가 아닌 일반 업무 파드에 `hostNetwork: true`나 `hostPID: true`를 복사해 붙여넣으면 노드 내 타 테넌트 프로세스와 트래픽이 그대로 노출된다.

---

## Code Examples

### 1. Docker Host `auditd` 6대 규칙 및 파일 권한 일괄 잠금
```bash
# /etc/audit/rules.d/docker.rules
cat <<'EOF' > /etc/audit/rules.d/docker.rules
-w /usr/bin/docker -k docker
-w /var/lib/docker -k docker
-w /etc/docker -k docker
-w /lib/systemd/system/docker.service -k docker
-w /lib/systemd/system/docker.socket -k docker
-w /etc/default/docker -k docker
EOF
augenrules --load && systemctl restart auditd
auditctl -l | grep docker

# Docker 설정 파일 소유권·권한 일괄 조치
chown root:root /lib/systemd/system/docker.service /lib/systemd/system/docker.socket \
                /etc/docker /etc/docker/daemon.json /etc/default/docker 2>/dev/null
chmod 644 /lib/systemd/system/docker.service /lib/systemd/system/docker.socket \
          /etc/docker/daemon.json /etc/default/docker 2>/dev/null
chmod 755 /etc/docker
chown root:docker /var/run/docker.sock && chmod 660 /var/run/docker.sock
```

### 2. Docker 데몬·런타임 하드닝 (`daemon.json` & 실행 점검)
```json
// /etc/docker/daemon.json
{
  "icc": false,
  "selinux-enabled": true,
  "no-new-privileges": true,
  "authorization-plugins": ["authz-broker"]
}
```
```bash
# 콘텐츠 신뢰성 전역 활성화 및 안전한 컨테이너 실행
echo 'export DOCKER_CONTENT_TRUST=1' >> /etc/bash.bashrc
docker network create app-net
docker run -d --name api --network app-net \
  --security-opt=no-new-privileges \
  --pids-limit 100 \
  -p 8080:8080 \
  my-registry/app:1.0

# 전체 컨테이너 런타임 4대 속성 일괄 진단
docker ps -qa | xargs -r docker inspect --format \
  '{{.Name}} User={{.Config.User}} SecOpt={{.HostConfig.SecurityOpt}} Pids={{.HostConfig.PidsLimit}} Userns={{.HostConfig.UsernsMode}}'
```

### 3. Kubernetes Master 핵심 플래그 (`kube-apiserver.yaml` 발췌)
```yaml
# /etc/kubernetes/manifests/kube-apiserver.yaml
spec:
  containers:
  - command:
    - kube-apiserver
    - --anonymous-auth=false
    - --service-account-lookup=true
    - --authorization-mode=Node,RBAC
    - --enable-admission-plugins=NodeRestriction,AlwaysPullImages,EventRateLimit
    - --admission-control-config-file=/etc/kubernetes/admission-config.yaml
    - --secure-port=6443
    - --tls-cert-file=/etc/kubernetes/pki/apiserver.crt
    - --tls-private-key-file=/etc/kubernetes/pki/apiserver.key
    - --client-ca-file=/etc/kubernetes/pki/ca.crt
    - --kubelet-certificate-authority=/etc/kubernetes/pki/ca.crt
    - --kubelet-client-certificate=/etc/kubernetes/pki/apiserver-kubelet-client.crt
    - --kubelet-client-key=/etc/kubernetes/pki/apiserver-kubelet-client.key
    - --service-account-key-file=/etc/kubernetes/pki/sa.pub
    - --tls-cipher-suites=TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256,TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256,TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384,TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384
    - --encryption-provider-config=/etc/kubernetes/enc/encryption-config.yaml
    - --audit-policy-file=/etc/kubernetes/audit-policy.yaml
    - --audit-log-path=/var/log/kubernetes/audit/audit.log
    - --audit-log-maxage=30
    - --audit-log-maxbackup=10
    - --audit-log-maxsize=100
```

### 4. PodSecurityAdmission(PSA) & Restricted Pod SecurityContext
```bash
# 네임스페이스에 restricted 프로파일 강제 적용
kubectl label --overwrite ns prod-tenant-a \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/warn=restricted
```
```yaml
# Restricted PSS 준수 Pod 스펙 (네임스페이스 공유 금지 + 최소 권한)
spec:
  hostNetwork: false
  hostPID: false
  hostIPC: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
```

### 5. Kubernetes Worker (`kubelet` config.yaml) & 파일 권한 조치
```yaml
# /var/lib/kubelet/config.yaml
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
authentication:
  anonymous:
    enabled: false
  x509:
    clientCAFile: /etc/kubernetes/pki/ca.crt
authorization:
  mode: Webhook
readOnlyPort: 0
protectKernelDefaults: true
rotateCertificates: true
serverTLSBootstrap: true
tlsCipherSuites:
  - TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256
  - TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256
  - TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384
  - TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384
```
```bash
# Master/Worker 핵심 파일 권한 일괄 적용
chmod 644 /etc/kubernetes/manifests/*.yaml /etc/kubernetes/{admin,scheduler,controller-manager}.conf 2>/dev/null
chmod 644 /etc/kubernetes/pki/*.crt && chmod 600 /etc/kubernetes/pki/*.key
chown root:root /var/lib/etcd && chmod 700 /var/lib/etcd
chmod 644 /etc/kubernetes/kubelet.conf /usr/lib/systemd/system/kubelet.service.d/10-kubeadm.conf /var/lib/kubelet/config.yaml 2>/dev/null
```

---

## Reference Tables

### 기술별 CCE 항목 수 및 핵심 양호 기준 요약

| 기술 (절 번호) | 영역 및 항목 수 | 핵심 양호(Pass) 기준 |
|---|---|---|
| **Docker (2.26)** | Host(8), 데몬 설정(4), 데몬 파일(12), 이미지·빌드(2), 런타임(6) — **32개** | **Host**: 최신 패치 / `docker`·`dockerroot` 그룹 불필요 사용자 제거 / 6대 경로 `auditd` 적용<br>**데몬**: `--icc=false` / `--authorization-plugin` / legacy registry v1 비활성화(v17.12+ 자동 양호) / `--security-opt=no-new-privileges`<br>**파일**: `docker.service`·`docker.socket`·`daemon.json`·`/etc/default/docker`(`root:root`, `644`), `/etc/docker`(`root:root`, `755`), `docker.sock`(`root:docker`, `660`)<br>**이미지/런타임**: 비-root `USER` / `DOCKER_CONTENT_TRUST=1` / `--selinux-enabled` / SSH 금지 / 1024 미만 포트 매핑 금지 / `--pids-limit` 설정(`0`·`-1` 금지) / `docker0` 미사용 / `--userns=host` 금지 |
| **Kubernetes Master (2.27)** | API Server(7), Controller Manager(2), etcd(2), PSA(2), 파일 권한(3), 패치(1) — **17개** | **API Server**: `--anonymous-auth=false` & `--service-account-lookup=true` / `--token-auth-file` 미사용 / `scheduler`·`controller-manager` `--bind-address=127.0.0.1` / `--authorization-mode` `AlwaysAllow` 금지(`Node,RBAC`) / Admission Plugin(`AlwaysAdmit` 제거, `AlwaysPullImages`·`NodeRestriction`·`EventRateLimit` 등) / SSL·TLS & cipher suites / 감사 로그 5대 플래그<br>**Controller**: `--use-service-account-credentials=true`·`--service-account-private-key-file` / `--root-ca-file`·`RotateKubeletServerCertificate=true`<br>**etcd**: `--encryption-provider-config`(`aescbc`+) / mTLS(`--client-cert-auth=true`, `--peer-client-cert-auth=true`, `--auto-tls=false`, `--peer-auto-tls=false`)<br>**PSA**: `securityContext` 5대 속성 + 네임스페이스 `enforce=restricted` / `hostNetwork`·`hostPID`·`hostIPC` `false`<br>**파일/패치**: 설정 7종 `644`, `*.crt` `644`·`*.key` `600`, `/var/lib/etcd` `700` / 최신 패치(`kubectl version`) |
| **Kubernetes Worker (2.28)** | Kubelet(4), 파일 권한(2), 패치(1) — **7개** | **Kubelet**: `--anonymous-auth=false` & `--read-only-port=0` / `--authorization-mode` `AlwaysAllow` 금지(`Webhook`) / `clientCAFile`·`tlsCertFile`·`tlsPrivateKeyFile`·인증서 갱신·안전한 `tlsCipherSuites`·`--hostname-override` 미사용 / `--protect-kernel-defaults=true`<br>**파일/패치**: `kubelet.conf`·`10-kubeadm.conf`·`config.yaml` `root:root` `644` 이하 / 인증서 `root:root` `644` 이하 / 최신 패치(`kubectl version`) |

---

## Worked Example

**시나리오**: 공공 클라우드용 멀티테넌트 SaaS를 자체 구축한 Kubernetes 1.28 클러스터(Master 3, Worker 6)에서 운영 중이다. CSAP 심사 전 `14.3.4 시스템 격리`와 `3.3.2 취약점 점검` 대응을 위해 마스터·워커 일괄 하드닝을 진행한다.

1. **사전 진단 (발견된 핵심 취약점 6건)**
   - Master: `kube-apiserver.yaml`에 `--audit-log-path`가 누락되어 있고, `--encryption-provider-config` 미설정으로 `etcd` 내 Secret이 평문 저장 중이다. `kube-scheduler.yaml`은 `--bind-address=0.0.0.0`으로 열려 있다.
   - PSA: 업무 네임스페이스(`tenant-a`, `tenant-b`)에 PSA 레이블이 없어 개발팀이 `runAsUser: 0`과 `hostNetwork: true`로 파드를 배포할 수 있는 상태다.
   - Worker: `/var/lib/kubelet/config.yaml`에 `readOnlyPort: 10255`가 열려 있고 `protectKernelDefaults`가 `false`다. `/etc/kubernetes/pki/apiserver.key` 권한이 `644`로 과도하다.
2. **단계별 무중단 조치**
   - **1단계(권한·바인딩)**: PKI 개인키를 `chmod 600 /etc/kubernetes/pki/*.key`, `/var/lib/etcd`를 `chmod 700`으로 잠그고, 마스터 1대씩 순차적으로 `kube-scheduler.yaml`과 `kube-controller-manager.yaml`의 `--bind-address=127.0.0.1`을 반영한다.
   - **2단계(암호화·감사 로그)**: `aescbc` 기반 `encryption-config.yaml`과 `audit-policy.yaml`을 배치한 뒤 `kube-apiserver.yaml`에 `--encryption-provider-config`와 감사 로그 5대 플래그를 적용하고, 기존 Secret을 `kubectl get secrets -A -o json | kubectl replace -f -`로 재암호화한다.
   - **3단계(PSA·Kubelet)**: 먼저 `warn=restricted`로 배포 위반 파드를 식별·수정한 뒤 `enforce=restricted`로 전환한다. 워커 노드는 커널 파라미터(`vm.overcommit_memory=1`, `kernel.panic=10` 등)를 Kubelet 기본값에 맞춘 후 `readOnlyPort: 0`, `protectKernelDefaults: true`, `authorization.mode: Webhook`을 적용하고 노드별로 드레인·재시작한다.
3. **심사 증적 채증**
   - 마스터·워커 설정 파일 및 `ps -ef` 스냅샷, `stat -c "%a %U:%G"` 권한 점검 결과, `kubectl get ns --show-labels` PSA 레이블 출력, `etcdctl get` 암호화 확인 캡처, `kubectl version` 출력을 묶어 CCE 조치 완료 증적으로 제출한다.

---

## Key Takeaways

- **Docker 32개 항목의 절반 이상은 호스트 위생이다**: `auditd` 6개 + 설정 파일 소유권/권한 12개 + `docker` 그룹 정리만 자동화(Ansible/Cloud-init)해도 19개 항목을 한 번에 닫을 수 있다.
- **컨테이너 런타임 4대 금지선**: `root` 실행 금지, `sshd` 금지, 1024 미만 포트 매핑 금지, `--userns=host` 금지를 CI/CD 파이프라인 정책(OPA/Kyverno)으로 강제하면 운영 드리프트를 막을 수 있다.
- **K8s Master는 인증·인가·암호화·감사의 4축으로 검증하라**: `--anonymous-auth=false`, `--authorization-mode=Node,RBAC`, `--encryption-provider-config(aescbc+)`, 감사 로그 5대 플래그가 하나라도 빠지면 치명적 결함이다.
- **K8s 1.25+에서는 PSP 대신 PSA(`restricted`)가 정답이다**: 네임스페이스 `enforce=restricted`와 파드 `securityContext` 5대 속성 + `hostNetwork`/`hostPID`/`hostIPC: false`를 표준 템플릿으로 고정하라.
- **Kubelet `protectKernelDefaults: true` 적용 전 OS sysctl 선점검이 필수다**: 커널 파라미터 값이 OS와 어긋난 상태에서 옵션을 켜면 `kubelet`이 기동을 거부하므로 반드시 사전 동기화 후 롤링 적용해야 한다.

---

## Connects To

- [ch04](ch04-asset-and-risk-management.md) — `3.1.1` 컨테이너 골든 이미지·Pod 자산 식별 및 `3.3.2` 연 1회 CCE 취약점 점검
- [ch10](ch10-virtualization-security.md) — `9.1.3` 가상화·컨테이너 격리 및 호스트 간섭 차단
- [ch11](ch11-access-control.md) — `10.1.2` 감사 로그 관리(API Server Audit Log) 및 `10.2` 최소 권한(RBAC·`docker` 그룹 통제)
- [ch12](ch12-network-security.md) — `11.1.4` 컴포넌트 간 TLS 1.2+ 암호화 및 `11.1.5` 관리 포트(`127.0.0.1` 바인딩) 격리
- [ch13](ch13-data-protection-and-encryption.md) — `12.3.1` 저장 데이터 암호화(`etcd` `aescbc`+) 및 PKI 개인키 보호(`600`)
- [ch15](ch15-public-sector-requirements.md) — `14.3.4` Kubernetes `NetworkPolicy`·PSA 기반 시스템 격리 및 비정상 통신경로 차단
