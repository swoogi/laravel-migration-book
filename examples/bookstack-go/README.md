# 13장 Laravel Go 문서 접근 실습

Laravel Go v0.1.1에서 서버 렌더링 목록, 검색, 문서 화면을 실행한다. 13장은 각 화면이 같은 읽기 조건을 쓰는 이유를 설명한다. 가상의 `Migration Lab`에는 `Common Runbook`과 `Restricted Runbook`이 있다. 공개 포트는 기본값 `127.0.0.1:18102`다. 실습 계정과 세션은 이 로컬 인스턴스에서만 사용한다.

| 역할 | 실습 계정 | 비밀번호 | 볼 수 있는 문서 |
| --- | --- | --- | --- |
| editor | `editor@example.test` | `EditorLab-2026!` | `Common Runbook`, `Restricted Runbook` |
| reader | `reader@example.test` | `ReaderLab-2026!` | `Common Runbook` |

## 기본 실습 데이터로 실행하기

예제 저장소 루트에서 아래 명령을 실행한다. 이미지와 모듈을 처음 가져올 때는 네트워크 연결이 필요하다. 점검기는 Python 3 표준 라이브러리를 사용한다.

```bash
cd examples/bookstack-go
chmod a+r pages.json
docker compose up --build -d --wait &&
python3 verify_access.py
```

브라우저에서 `http://127.0.0.1:18102/login`에 접속하고 계정 하나로 로그인한다. `Runbook`을 검색해 공통 문서를 연다. 상세 화면의 `Document list`로 목록에 돌아가 `Restricted`를 검색한다. 뒤 검색에서는 editor에게 제한 문서 한 건, reader에게 빈 목록이 보인다. 제한 문서의 주소 `http://127.0.0.1:18102/books/migration-lab/page/restricted-runbook`을 직접 열어 응답을 확인한다. 다른 계정은 별도 브라우저 프로필 또는 로그아웃 뒤에 시험한다.

`verify_access.py`는 각 계정을 별도 쿠키 저장소에서 로그인시킨다. GET 로그인 폼에서 받은 `_token`을 동일 쿠키 저장소의 POST에 넣는다. 새 세션으로 HTML 및 JSON 목록·검색, 직접 URL, 문서 ID·수정 번호·본문을 확인한다. 로그아웃 뒤에는 복사해 둔 이전 세션으로 JSON 목록을 열어 HTTP `401`을 확인한다. [Laravel Go 세션](https://laravel.com/go/docs/session) · [Laravel Go CSRF](https://laravel.com/go/docs/csrf)

기본 파일을 연결한 상태에서 다음 명령으로 검사기에만 공통 문서의 수정 번호가 1 큰 임시 파일을 준다. `editor: direct page revision did not match`와 종료 코드 1을 확인한 다음 `python3 verify_access.py`를 다시 실행하면 두 계정이 통과한다.

```bash
python3 revision_mismatch.py
```

Go 포트를 바꿨다면 이 명령과 `verify_access.py`에 같은 `--url`을 준다.

| 경로 | 용도 |
| --- | --- |
| `GET /login`, `POST /login` | 로그인 폼과 인증, 성공 시 `303` |
| `GET /`, `GET /search?q=Runbook` | 서버에서 렌더링한 문서 목록과 검색 결과 |
| `GET /api/pages`, `GET /api/search?q=Runbook` | 현재 세션이 읽을 수 있는 페이지 요약을 JSON으로 응답 |
| `GET /books/migration-lab/page/{slug}` | 읽기 허용 시 HTML `200`, 제한 또는 누락 시 `404` |
| `POST /logout` | 현재 실습 세션 폐기 |

## BookStack에서 가져온 데이터를 사용하기

13장 마지막 실습과 15장에서는 원본 예제에서 변환한 JSON을 사용한다. 이번 변환의 `Exported 2 restored pages`와 제한 문서의 역할 출력을 확인한 뒤 해당 JSON을 연결한다. `examples/bookstack-go`에서 아래를 실행한다. 컨테이너는 이 파일을 읽기 전용으로 연다. 같은 경로의 파일을 새로 썼다면 컨테이너를 재생성한다. [원본 실행 안내](../bookstack-reference/README.md)

```bash
fixture="$(cd ../bookstack-reference && pwd)/.results/pages.json"
BOOKSTACK_FIXTURE="$fixture" docker compose up -d --force-recreate --wait &&
python3 verify_access.py --fixture "$fixture"
```

파일은 `book_slug`와 `pages`를 담는다. `pages`의 각 항목은 `id`, `slug`, `title`, `revision`, `text`, `read_roles`를 담고, 앞의 값은 원본에서 보존한다. `read_roles`는 이 장의 두 실습 역할을 대상으로 관찰한 읽기 허용 결과다. 포트를 바꾸려면 `BOOKSTACK_GO_PORT`를 지정하고 검증기의 `--url`에도 같은 주소를 사용한다.

실습을 마치면 예제 디렉터리에서 `docker compose down`을 실행한다. 이 프로젝트의 컨테이너와 네트워크를 정리한다. 앱 키와 메모리 세션은 컨테이너가 재시작하면 다시 시작한다.
