# Chapter 25: 라이브 포렌식과 Windows 사고 분석

## Core Idea

사고 현장에서는 시스템 상태가 바뀌기 전에 휘발성 정보를 신속히 확보하고, 이후 파일·설정·로그·네트워크 증거를 서로 대조해야 한다. Windows 분석은 시각과 부팅 시점, 프로세스 계보, 실행 파일·DLL·열린 파일, 연결·계정·공유, 자동실행 흔적을 함께 살피는 데서 출발한다.

## Frameworks Introduced

### 1. Windows 초동 휘발성 정보 수집
- **When to use**: Windows 서버나 단말에서 침해가 의심되며 시스템이 아직 실행 중일 때 사용한다.
- **How**:
  1. 시스템 날짜·시간과 부팅 시점을 기록하고, 다른 시스템·로그와 시간대 차이가 있는지 표시한다.
  2. 프로세스 목록과 부모-자식 관계를 수집한다. 이름만 보지 말고 실행 경로, 명령행, 실행 시각, 참조 DLL·파일을 함께 살핀다.
  3. 열린 포트·연결·인터페이스, 계정·그룹·로그인, 공유·세션과 실행 중 서비스를 확인한다.
  4. 결과를 원본 시스템과 분리된 저장 위치에 시간·수집자·명령·도구 버전과 함께 보관한다.
  5. 수집 결과를 정상 기준선, 패치 상태, 웹·보안장비 로그와 대조해 이상 징후를 좁힌다.

### 2. 실행 흔적의 교차검증
- **When to use**: 정상 프로그램으로 위장하거나 프로세스·파일·서비스·네트워크 정보를 숨기는 공격이 의심될 때 적용한다.
- **How**: 프로세스 트리와 실행 경로 → DLL·열린 파일 → 포트와 해당 프로세스 → 자동실행 레지스트리·서비스 → 계정·그룹·공유 → 시스템 및 보안 로그 순서로 연관성을 찾는다. 한 도구의 출력에만 의존하지 않고 서로 다른 정보원과 기준선으로 확인한다.
- **Failure mode**: 시스템 명령이나 로그가 공격자에 의해 변조됐을 수 있다. 목록에 없다는 사실만으로 프로세스·파일이 존재하지 않는다고 결론내리지 않는다.

## Reference Tables

| 확인 대상 | 질문 | 교차 확인 단서 |
|---|---|---|
| 시각·부팅 | 시스템 시각이 정상인가, 사고 시각과 맞는가? | date/time, uptime, 로그 시각 |
| 프로세스 | 낯선 프로세스·부모 관계·경로가 있는가? | 프로세스 트리, 명령행, DLL, 파일 핸들 |
| 네트워크 | 비정상 포트·외부 연결·리스너가 있는가? | netstat, 포트 소유 프로세스, NIC 상태 |
| 계정·세션 | 알 수 없는 계정·관리자 그룹·세션이 있는가? | 로컬 계정/그룹, 로그인 기록, 공유 |
| 지속성 | 재부팅 후 다시 실행될 경로가 있는가? | 시작 레지스트리, 서비스, 예약 작업 |
| 완전성 | 로컬 정보가 숨겨지거나 조작됐을 가능성이 있는가? | 독립 로그, 신뢰 가능한 수집 매체, 오프라인 분석 |

## Code Examples

현행 Windows 대응에서는 조직이 검증한 도구와 절차로 정보를 보존한다. 아래 기본 명령은 상태 확인을 위한 예시이며, 원본에 쓰기를 유발하지 않도록 출력은 승인된 별도 증거 저장소로 보낸다.

```powershell
Get-Date -Format o
Get-CimInstance Win32_OperatingSystem | Select-Object LastBootUpTime, Caption, Version
Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId, Name, ExecutablePath, CommandLine
Get-NetTCPConnection | Select-Object State, LocalAddress, LocalPort, RemoteAddress, RemotePort, OwningProcess
Get-LocalUser
Get-LocalGroupMember Administrators
```
- **What it demonstrates**: 시각·부팅·프로세스·네트워크·계정 정보를 읽기 중심으로 수집해 후속 분석의 기준을 만든다. 명령 실행 자체도 시스템 상태와 로그에 영향을 줄 수 있으므로 조직의 포렌식 절차를 우선한다.

## Historical Image Evidence (2010)

The 2010 guide’s host screenshots show why process names alone are insufficient: compare process/DLL paths with listening ports, services, scheduled tasks, autoruns, registry entries, event logs, and file timestamps (pp. 36–60). These are period-specific screens and indicators, not current tool recommendations; see [figures.md](../figures.md).

## Key Concepts

- **프로세스 계보**: 부모·자식 프로세스 관계로 서비스·로그온·예약 작업 등 실행 기원을 좁히는 분석 단서.
- **자동실행 지점**: 로그인·부팅 시 다시 실행되도록 설정된 레지스트리·서비스·작업 스케줄러 등 지속성 경로.
- **루트킷**: 프로세스·파일·레지스트리·서비스·네트워크 흔적을 은폐하거나 시스템 동작을 조작하는 구성 요소.
- **독립 증거원**: 침해된 호스트의 로컬 출력만으로 결론내리지 않도록 보완하는 원격 로그, 네트워크 장비 기록, 신뢰 가능한 이미지·기준선.
- **시간 기준선**: 시스템 시계, 로그 시간대, 수집기 시각, 부팅 시점의 차이를 분석에 반영하는 기준.

## Anti-patterns

- **프로세스 이름만 보고 정상 판정**: 정상 이름을 위장할 수 있으므로 경로·명령행·부모·DLL·네트워크 연결을 함께 본다.
- **감염 의심 호스트에서 검사 도구를 무계획하게 실행**: 도구 실행으로 흔적이 바뀔 수 있다. 수집 절차·도구 출처·실행 시각을 통제하고 기록한다.
- **오래된 도구 안내서를 현재 운영 기준으로 그대로 적용**: 문서에 나온 일부 유틸리티와 URL은 오래됐을 수 있다. 현행 지원 도구를 검증하고 조직 절차와 법적 요건을 따른다.

## Key Takeaways

1. 시스템 시각·부팅 시점과 휘발성 상태를 먼저 확보한다.
2. 프로세스, 네트워크, 계정, 자동실행 흔적을 연결해 분석한다.
3. 감염된 호스트의 출력은 불완전할 수 있으므로 원격 로그·네트워크 증거와 대조한다.
4. 수집 도구·명령·시간·수집자를 기록해 재현성과 증거 신뢰성을 보존한다.

## Connects To

- **ch24**: 7단계 대응 절차 중 초기대응·사고조사에서 이 분석 순서를 활용한다.
- **ch26**: Linux 시스템의 휘발성 정보와 무결성 검증을 비교한다.
- **ch20**: 웹 로그와 애플리케이션 흔적을 호스트 분석에 연결한다.
