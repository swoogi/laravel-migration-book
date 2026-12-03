# BookStack 원본과 Laravel Go 읽기 검증

2026-12-03에 macOS Apple Silicon Colima의 Linux `aarch64`, Docker Engine 28.4.0, Compose 5.0.2에서 실행했다. 브라우저는 Chrome 158.0.8127.91, 자동화는 Playwright Core 1.65.2였다. WSL2와 Linux `amd64` 기동은 추가 검증 대상이다.

| 구성 | 검증 버전 |
| --- | --- |
| PHP 원본 | BookStack v26.09.3, 커밋 `bf680915b6dbaf93eee5234ec72dc33bc5abafbf`, LinuxServer.io 이미지, PHP 8.5.13 |
| 데이터베이스 | MariaDB 11.4.14 고정 이미지 |
| 읽기 대상 | Laravel Go v0.1.1, Go 1.27.4 컨테이너 빌드 |

## 원본 데이터와 복사본

BookStack API로 책장, 책, 챕터, 두 읽기 계정, 두 페이지를 생성했다. 공통 페이지의 Markdown과 제목을 변경하고 버전 `2`에 변경 설명 `Review checklist and rename page`가 남았음을 확인했다. 제한 페이지에는 `shift-note.txt`를 업로드했다.

MariaDB 덤프를 별도 `bookstack_restore` 스키마에 복원했다. 복원한 책장-책 관계, 페이지 ID `4`·`5`와 책·챕터 관계, 버전 행, 제한 페이지의 첨부 연결을 확인했다. 복원한 편집기 형식·Markdown·저장 HTML을 원본 API와 대조했고, 공통 페이지의 강조 문구를 렌더링된 HTML에서 확인했다. 두 계정으로 원본 API를 조회해 목록, `Runbook` 검색, 직접 열기의 읽기 결과를 얻었다. 제한 첨부파일은 편집 계정에서 원래 파일과 바이트가 같았고 일반 열람 계정에는 `404`를 반환했다.

## 읽기 화면과 API

복원한 페이지의 ID·제목·슬러그·수정 번호·본문과 원본에서 확인한 역할별 읽기 결과를 JSON으로 만들고 Laravel Go 서비스에 읽기 전용으로 연결했다. Go 검증기는 두 계정의 별도 세션, HTML과 JSON의 목록·검색, 직접 열기의 상태, 표시한 페이지 ID와 수정 번호, 로그아웃 뒤 이전 세션 폐기를 검사했다.

| 계정 | PHP와 Go의 목록·검색 | 제한 문서 직접 열기 |
| --- | --- | --- |
| `editor` | `Common Runbook`, `Restricted Runbook` | 두 구현에서 `200` |
| `reader` | `Common Runbook` | 두 구현에서 `404` |

`node browser-check.mjs`는 Chrome에서 PHP와 Go에 각각 로그인하고 목록 링크, 검색 링크, 직접 접근, Go 문서 ID·수정 번호를 확인했다. PHP에서 공통 문서의 `/link/{id}`와 이전 슬러그가 현재 슬러그로 이어졌고, 수정 이력 화면에는 입력한 변경 설명이 있었다. PHP의 제한 첨부파일 응답은 두 계정의 접근 판정과 일치했다. 자동화는 로그인 버튼의 표시 문자열 대신 폼 구조를 사용해 원본의 한국어 로그인 화면에서도 동작했다.

개정판을 준비하며 고유한 Compose 프로젝트와 실습 복사본으로 12~15장의 원본 관찰부터 다시 실행했다. 원본 API에서 얻은 목록 ID는 `editor`가 4·5, `reader`가 4였고 검색과 직접 조회도 예상한 열람 범위와 일치했다. 복원한 공통 문서의 현재 슬러그는 `common-runbook`, 편집 형식은 Markdown, 수정 번호는 2였다. 기본 Go 입력과 복원 데이터로 만든 입력을 차례로 확인하고, Chrome에서 두 역할로 원본과 대상의 목록·검색·직접 열기를 다시 대조했다. 숫자 ID는 이 실행에서 생성된 값이다.

## 13장 제한 문서 한 건 재검증

별도의 빈 Compose 프로젝트에서 PHP와 MariaDB를 시작하고 두 계정과 두 문서를 새로 만들었다. `python3 lab.py observe`로 원본을 조회한 뒤 `sh snapshot.sh`와 `python3 lab.py project`로 다시 복원했다. 제한 문서 행에서 얻은 값은 `5 restricted-runbook ['editor']`였다. 13장의 기본 Go 파일에서 같은 슬러그는 ID 102였다. 복원 파일을 연결하고 컨테이너를 재생성한 뒤의 응답은 다음과 같았다.

| 계정 | PHP와 Go에서 본 목록 ID | 두 구현에서 `Restricted` 검색 | 제한 문서 직접 조회 |
| --- | --- | --- | --- |
| editor | `[4, 5]` | `200`, `[5]` | 두 구현에서 `200` |
| reader | `[4]` | `200`, `[]` | 두 구현에서 `404` |

Go 검사기는 기본 파일과 복원 파일 각각에서 JSON 및 HTML의 목록과 두 검색어를 확인했다. 기본 파일을 사용하는 동안 검사기에만 공통 문서 수정 번호를 1 올린 복사본을 주자 직접 조회의 수정 번호 불일치로 종료 코드 1이 나왔다. 복원 뒤에는 검사기의 임시 복사본에서 `Restricted`의 기대값을 유지하고 실제 요청에 `Runbook`을 보냈다. editor의 검사에서 `expected [5], got [4, 5]`로 멈췄다. Chrome에서도 원본과 Go에 두 계정으로 로그인해 두 검색어의 결과 링크와 직접 열기를 대조했고, 원본의 예전 주소·영구 링크·수정 이력·첨부파일 검사도 통과했다.

## 13·15장 명령과 복원 재시도

빈 실습 DB에서 두 문서를 새로 만들어 13장과 15장의 명령을 다시 실행했다. 기본 Go에서 `python3 revision_mismatch.py`는 `editor: direct page revision did not match`를 출력하고 종료 코드 1을 돌려줬다. 기본 포트 18102와 `--url http://127.0.0.1:28102`에서 같은 결과를 얻었다. 원래 입력으로 되돌린 검사는 두 포트에서 editor 2건, reader 1건으로 통과했다.

복원 재시도에는 정상 스냅샷과 출력 JSON의 복사본을 썼다. 스냅샷 사본의 공통 문서 수정 번호만 2에서 3으로 바꿔 변환하자 `Live and restored page differ at revision_count`에서 종료 코드 1이 나왔다. 기존 출력 사본은 원래 파일과 바이트가 같았다. `&&`로 연결한 뒤 단계가 멈춰 이번 내보내기의 성공 메시지와 문서 조회 결과는 출력되지 않았다.

정상 원본으로 다시 덤프·복원해 `Exported 2 restored pages`를 확인했다. `python3 inspect_page.py restricted-runbook`에서 ID 5, 수정 번호 1, 역할 `['editor']`를 읽었다. `common-runbook`에서는 ID 4, 수정 번호 2, 역할 `['editor', 'reader']`가 나왔다. Go를 재생성한 뒤 역할별 검사와 Chrome 비교가 통과했다. Chrome에서 reader가 공통 문서를 열고 `Document list`로 돌아가 `Restricted`를 검색했을 때 화면에는 `No documents found.`가 표시됐다.

Go에서의 기존 계정·세션 이전, 권한 규칙의 전체 재현, 원본 링크·수정 이력·첨부파일 제공은 후속 검증 대상이다. [원본 재현 절차](../examples/bookstack-reference/README.md) · [Go 재현 절차](../examples/bookstack-go/README.md)
