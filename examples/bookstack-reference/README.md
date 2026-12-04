# BookStack v26.09.3 원본과 Go 읽기 예제 비교

BookStack PHP 원본은 BookStack 문서가 안내하는 LinuxServer.io 이미지로 실행한다. MariaDB에는 합성 문서 두 건을 저장한다. 소스는 [BookStack v26.09.3](https://github.com/BookStackApp/BookStack/releases/tag/v26.09.3), 초기 설정과 이미지 옵션은 [LinuxServer.io BookStack 문서](https://docs.linuxserver.io/images/docker-bookstack/)를 기준으로 한다. PHP의 기본 포트는 `18101`, Go의 기본 포트는 `18102`이며 둘 다 루프백에 바인딩한다.

기본 포트를 다른 서비스가 사용 중이면 실습을 시작하기 전에 두 터미널 모두에서 `export BOOKSTACK_PHP_PORT=38101 BOOKSTACK_GO_PORT=38102`처럼 빈 포트를 지정한다. Compose와 Python·브라우저 검사가 같은 값을 사용한다. 본문의 브라우저 주소에서도 포트 번호를 바꾼다.

## PHP 원본 실행과 예제 데이터 준비

저장소 루트에서 예제 디렉터리로 이동한다. `.env`가 없다면 실습용 앱 키를 생성한다. Docker가 시작된 터미널에서 실행하며, Windows에서는 WSL2 Ubuntu 터미널을 사용한다.

```bash
cd examples/bookstack-reference
if [ ! -e .env ]; then
  (umask 077
   printf 'BOOKSTACK_APP_KEY=base64:%s\n' "$(openssl rand -base64 32)" > .env)
fi
docker compose up -d --wait
```

다음 명령은 초기 관리자에게 실습 토큰을 만들고, 기존 BookStack API로 책장·책·챕터·문서·역할·첨부파일을 추가한다. 이후 두 읽기 계정의 API 토큰을 만든다. 토큰은 `.results` 아래에 저장한다. 이미 데이터를 생성한 원본에서는 `seed`를 건너뛸 수 있다.

```bash
umask 077
mkdir -p .results
docker compose exec -T -e BOOKSTACK_FIXTURE_EMAIL=admin@admin.com \
  bookstack-php sh -c 'cd /app/www && php' \
  < mint-token.php > .results/admin.token
python3 lab.py seed
for role in editor reader; do
  docker compose exec -T -e "BOOKSTACK_FIXTURE_EMAIL=$role@example.test" \
    bookstack-php sh -c 'cd /app/www && php' \
    < mint-token.php > ".results/$role.token"
done
```

| 계정 | 실습 비밀번호 | 읽을 수 있는 페이지 |
| --- | --- | --- |
| `editor@example.test` | `EditorLab-2026!` | `Common Runbook`, `Restricted Runbook` |
| `reader@example.test` | `ReaderLab-2026!` | `Common Runbook` |

두 계정으로 PHP에서 관찰한 문서 ID와 제한 문서의 직접 조회 상태를 적는다. `Runbook`은 두 문서에 모두 일치하고, `Restricted`는 제한 문서에만 일치한다.

```bash
python3 lab.py observe
```

## 원본 DB 복원과 읽기용 JSON 생성

`snapshot.sh`는 실습 DB를 덤프해 같은 MariaDB 인스턴스의 별도 `bookstack_restore` 스키마에 복원한다. `snapshot.sql`은 복원 스키마에서 책장·책·챕터·페이지 관계, 수정 이력, 첨부 관계를 읽는다. `lab.py project`는 이 관계를 확인한 뒤 페이지 ID·슬러그·본문·수정 번호와 원본 API에서 두 계정으로 관측한 읽기 허용 결과를 `.results/pages.json`에 기록한다. 첨부파일 바이트는 원본 API에서 검사한다.

```bash
sh snapshot.sh &&
python3 lab.py project &&
chmod a+r .results/pages.json &&
python3 inspect_page.py restricted-runbook
```

현재 실행에서 `Exported 2 restored pages`로 시작하는 줄과 제한 문서의 `pages.json read_roles ['editor']`를 확인한다. 앞 명령이 실패하면 뒤의 조회는 실행되지 않는다. 이전 회차의 파일이 남아 있을 수 있으므로 오류를 확인하고 위 블록부터 다시 실행한다.

이 파일을 Go에 연결해 재기동한다. Go가 출력하는 목록, `Restricted` 검색 ID와 제한 문서 직접 조회 상태를 같은 계정의 PHP 출력과 대조한다.

```bash
fixture="$PWD/.results/pages.json"
cd ../bookstack-go
BOOKSTACK_FIXTURE="$fixture" docker compose up --build --force-recreate -d --wait &&
python3 verify_access.py --fixture "$fixture"
```

## 제한 문서 열람 권한의 회수와 복원

원본과 Go의 역할별 조회를 비교한 뒤 원본 디렉터리에서 실행한다. 두 문서의 PHP 조회 상태와, 방금 Go에 넘긴 파일의 허용 역할을 대조한다.

```bash
python3 lab.py rehearse-revocation
```

제한 문서는 같은 editor 토큰으로 `200 → 404 → 200`, 공통 문서는 세 번 모두 `200`이다. 저장된 Go 입력에는 `['editor']`가 남는다. 마지막 `restored`를 확인한 뒤 다음 실습으로 넘어간다. 실행 중 전원이 꺼지는 등 복원이 중단되면 `python3 lab.py restore-lab-grant`를 실행하고 `python3 lab.py observe`로 처음 상태를 확인한다.

## 선택 실습 · 두 브라우저 화면 비교

두 서비스를 실행한 뒤 `examples/bookstack-reference`에서 테스트한다. Node.js 20 이상과 설치된 Google Chrome을 사용한다. WSL2에서는 Ubuntu 터미널에서 Node.js와 Linux용 Google Chrome을 실행할 수 있어야 한다. 역할별로 PHP와 Go에 로그인해 목차, 검색, 직접 열기를 비교하고, PHP에서 원본 주소와 수정 이력·첨부파일을 추가 확인한다. [Playwright의 Chrome 실행 안내](https://playwright.dev/docs/browsers#google-chrome--microsoft-edge)

```bash
npm install --no-save --no-package-lock playwright-core@1.65.2
node browser-check.mjs
```

실습 종료 시 각 예제 디렉터리에서 `docker compose down`을 실행한다. 이 명령은 원본의 MariaDB와 BookStack 설정 볼륨을 보존한다. 빈 원본부터 실습을 다시 시작하려면 원본 예제의 `docker compose down --volumes`로 이 실습 프로젝트의 볼륨을 제거한 뒤 데이터를 새로 만든다.
