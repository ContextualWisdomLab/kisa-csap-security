# 글꼴 정책

## 기본 정의

- 생성기는 원본 서식처럼 `바탕`을 요청한다. `ascii`, `hAnsi`, `eastAsia`, `cs` 글꼴 슬롯을 모두 `바탕`으로 쓴다.
- PDF 렌더 시 원본 DOCX는 바꾸지 않는다. 임시 작업 사본에서 모든 문자를 포함 글꼴의 실제 cmap과 대조하고, 글꼴이 바뀌는 지점에서만 `w:r`를 나누어 네 슬롯을 같은 포함 글꼴로 명시한다. 본문·표·텍스트 상자·머리글·바닥글·각주·미주·메모·사용 중인 목록 기호를 검사한다.
- 기본 글꼴은 **Noto Serif KR**이다. 기본 글꼴에 없는 문자는 Noto Sans Math, Noto Sans Symbols, Noto Sans Symbols 2, Noto Emoji 순서의 실제 지원 글꼴로 대체한다. 그림 문자 묶음은 Noto Emoji를 먼저 사용한다. 자소 묶음(`\X`)은 run 경계를 넘어도 함께 유지하며 ZWJ·이형 선택자 자체를 미지원 문자로 오인하지 않는다.
- 다섯 글꼴 어디에도 없는 표시 문자는 PDF를 만들기 전에 실패한다. 오류에 `U+XXXX`와 XML 위치를 표시하며 빈 상자 PDF를 만들지 않는다. `w:sym`처럼 글자 코드로 판정할 수 없는 기호와 OMML 수식에서 지원되지 않는 문자도 추측하지 않고 실패한다. OMML이 있으면 Office 수식 글꼴이 쓰일 수 있다는 경고를 영수증에 남기며, 결과 PDF에 다른 글꼴이 섞이면 렌더도 실패한다.
- Noto Emoji는 단색이다. 컬러 Apple Color Emoji는 사용하지 않는다. cmap 지원은 ZWJ·국기·키캡·피부색 조합의 실제 shaping을 증명하지 않으므로 영수증의 `shaping_verified`는 항상 `false`다. 그런 조합이 있으면 PDF 텍스트와 쪽 이미지를 확인한다.

## 포함 파일

모든 글꼴은 `https://github.com/google/fonts` 고정 커밋 `2fe1e8c6b137fb13041a7cfca6fdcd8a910ea4dc`에서 가져온 OFL-1.1 파일이다. 각 디렉터리에 원본 `OFL.txt`, `METADATA.pb`와 정확한 크기·SHA-256을 기록한 `source.json`이 있다. `font_support.py --inventory`와 렌더 명령은 모든 해시, 여분 파일, OFL, 커밋, 글꼴 내부 family 이름과 총 크기를 검사한다.

- `noto-serif-kr/NotoSerifKR-wght.ttf`: 23,795,420 bytes, SHA-256 `11f8d5de6f1b79195efba3828aaa2ec95c1178f5ae976fb23c8d53250a9938f3`
- `notosansmath/`, `notosanssymbols/`, `notosanssymbols2/`, `notoemoji/`: 각 `source.json`에 정확한 해시를 기록

글꼴 디렉터리 전체는 28,444,745 bytes다. 가장 큰 파일도 [GitHub의 50MiB 경고 및 100MiB 차단 기준](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)보다 작고 이 저장소에는 LFS 추적 규칙이 없다. 따라서 일반 Git 파일로 보관한다. 글꼴을 갱신하면 크기·해시·출처·라이선스와 실제 렌더를 다시 검증한다.

## PDF 렌더

저장소 루트에서 `terminal`로 실행한다.

```text
python skills/ai-compliance-report/scripts/render_pdf.py --input output/report.docx --output-dir output/report-pdf --renderer auto
```

- `auto`: LibreOffice가 있으면 사용하고, 없으면 로컬 Microsoft Word를 사용한다. 둘 다 없으면 출력 폴더를 만들지 않고 종료 코드 2로 실패한다.
- `libreoffice`: 실행 전용 fontconfig에 다섯 포함 글꼴 폴더만 넣고 `바탕`/`Batang`을 Noto Serif KR에 연결한다. 전역 글꼴 설정은 바꾸지 않는다.
- `word`: 다섯 포함 글꼴을 현재 사용자 글꼴 폴더의 작업 전용 하위 폴더에 임시 등록한 뒤 Word로 내보낸다. 끝나면 이 작업이 만든 파일과 등록만 제거한다. 기존 글꼴은 바꾸지 않는다. Word는 비공개 작업 사본만 열고 닫으며, 사용자가 연 문서를 저장하거나 닫지 않고 Word를 종료하지 않는다.
- 선택한 렌더러가 실패해도 다른 렌더러로 자동 전환하지 않는다.

결과 PDF는 Poppler `pdffonts`로 검사한다. 모든 글꼴이 실제로 포함되어 있고 다섯 포함 글꼴 중 하나여야 한다. 통과한 PDF만 새 출력 폴더에 쓰며 `render-receipt.json`에 원본·준비 사본·PDF 해시, 렌더러, 사용·대체 글꼴, 복합 문자열과 임베드 글꼴을 남긴다. 검사 성공은 글꼴 정책 확인이며 전체 쪽 이미지 검수를 대신하지 않는다.

필수 Python 의존성은 `requirements.txt`의 `python-docx`, `fonttools`(MIT), `regex`(Apache-2.0 및 CNRI-Python)다. AGPL 라이브러리는 사용하지 않는다. Poppler `pdffonts`가 없으면 종료 코드 2로 실패하고 출력 폴더를 만들지 않는다.

## 렌더러 설치와 권한

- LibreOffice: macOS는 조직 정책상 허용된 경우 `brew install --cask libreoffice` 또는 [공식 설치본](https://www.libreoffice.org/download/download-libreoffice/)을 사용한다. Windows는 공식 설치본, Linux는 승인된 배포판 패키지를 사용한다.
- Word for Mac: `/Applications` 또는 `~/Applications`의 Microsoft Word를 감지한다. 처음 실행할 때 macOS가 실행 앱(터미널, SSH 등)의 Word 제어를 물으면 **시스템 설정 → 개인정보 보호 및 보안 → 자동화**에서 허용한다. 권한이 거부되거나 Word 대화상자가 나타나면 시간 초과로 실패하며 PDF를 만들지 않는다.
- Word for Windows: PowerShell COM으로 새 Word 인스턴스를 만들고, 그 인스턴스만 종료한다. 사용자별 글꼴 폴더와 HKCU 등록은 작업 전용 값만 정리한다.

현재 확인 범위: LibreOffice 문자·대체 글꼴 회귀는 실제 실행을 통과했다. Word for Mac 자동화는 구현과 모의 테스트를 마쳤으나 실제 실행은 macOS 자동화 권한 거부로 PDF 생성 전에 중단되었다. Windows Word는 모의 테스트만 통과했으며 실제 Windows 실행은 미검증이다. 설치 감지는 라이선스·권한 또는 렌더 성공을 보증하지 않는다.

## 외부에서 만든 PDF 검사

다른 실제 Office 환경에서 내보낸 PDF는 원본을 바꾸지 않고 검사만 할 수 있다.

```text
python skills/ai-compliance-report/scripts/render_pdf.py --verify-pdf output/other-report.pdf --output-dir output/other-check
```

기본 정책은 포함 Noto 글꼴만 허용한다. 바탕을 그대로 쓴 PDF에 한해 `--font-policy batang-or-noto`를 추가한다. 이 모드는 렌더·문자 대체를 하지 않으며 새 폴더에 `verify-receipt.json`만 쓴다.

## 라이선스

글꼴 파일은 문서와 별개다. 포함 글꼴을 재배포할 때는 각 `OFL.txt`를 함께 제공한다. 글꼴 파일 자체를 단독 판매하거나 다른 라이선스로 재배포하지 않는다. OFL은 이 글꼴로 작성한 문서에 적용되지 않는다. 이는 라이선스 원문의 요약이며 법률 자문이 아니다.
