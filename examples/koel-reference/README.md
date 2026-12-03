# Koel v10.0.0 원본 실행과 비교

Koel의 공식 `phanan/koel` 이미지를 다이제스트로 고정한다. 이미지에 포함된 Vue 프런트엔드와 Laravel PHP 애플리케이션을 실행하고, 저장소의 생성기로 만든 WAV 한 곡을 읽기 전용으로 연결한다. 원본의 테스트 데이터베이스와 앱 키는 실습 컨테이너에 생성된다. 공개 포트는 기본값 `127.0.0.1:18089`다. [Koel v10.0.0 릴리스](https://github.com/koel/koel/releases/tag/v10.0.0) · [Koel 공식 Docker 이미지](https://github.com/koel/docker)

## PHP 원본 시작하기

저장소 루트에서 다음 명령으로 합성 음원을 만든다. Compose를 실행하고 컨테이너 안에서 스캔한다. 같은 스캔을 다시 실행하면 기존 곡을 변경하지 않았다는 출력이 예상된다. macOS Colima에서는 압축을 사용자 홈 디렉터리 아래에 풀어 음원 경로가 Linux VM에도 공유되도록 한다. PHP 포트를 바꿀 때는 기동하기 전에 `export KOEL_PHP_PORT=28089`처럼 사용할 포트를 지정한다.

```bash
python3 examples/koel-rust/generate_fixture.py \
  examples/koel-reference/.media/tone.wav
cd examples/koel-reference
docker compose up -d --wait
docker compose exec -T --user www-data koel-php \
  php artisan koel:scan --jobs=1 --no-interaction
```

`python3 check.py --reference-only`는 이 실습용 인스턴스에 개발용 기본 계정 `admin@koel.dev`로 로그인한다. `tone`을 포함하는 `Migration Lab` 재생목록이 없으면 만든다. 서명된 재생 URL을 받고 전체 응답, 바이트 범위, `HEAD`를 확인한다. 토큰과 서명된 URL은 출력에 담지 않는다. 스냅숏을 만들기 전에 같은 디렉터리에서 실행한다.

```bash
python3 check.py --reference-only
```

## 원본 데이터 복사본 만들기

스캔과 재생목록 확인이 끝난 상태에서 PHP 서비스를 잠시 멈추고 SQLite 파일을 복사한다. `stop`과 `start`는 컨테이너를 유지하므로 곡과 재생목록 ID가 그대로 남는다. 아래 명령은 `examples/koel-reference`에서 실행한다.

```bash
mkdir -p .results
docker compose stop koel-php
docker compose cp koel-php:/var/www/html/database/lab.sqlite \
  .results/source.sqlite
docker compose start --wait koel-php
python3 check.py --reference-only --snapshot .results/source.sqlite
```

비교기는 복사본을 읽기 전용으로 열고 `playlist_song`과 `songs`를 조인한다. API에서 받은 재생목록과 곡 ID를 해당 행과 대조하고, 한 곡의 위치가 1인지 검사한다. 이 파일은 실습용 데이터다. 실제 서비스의 데이터베이스에는 다른 백업·접근 조건이 적용된다.

## Laravel Rust 파일 응답과 비교하기

[Rust 실행 안내](../koel-rust/README.md)를 따라 Rust 서비스를 시작한다. 포트를 바꿨다면 이 터미널에도 각 서비스를 시작할 때 쓴 포트를 내보낸다. 예를 들어 두 서비스를 28089와 28090에서 시작했다면 `export KOEL_PHP_PORT=28089 KOEL_RUST_PORT=28090`을 실행한다. 기본값은 PHP `18089`, Rust `18090`이다. 개별 실행에서는 `--php`에 PHP 서버 주소를, `--rust-play`에 Rust의 전체 재생 URL을 지정할 수 있다. 각 옵션이 해당 환경변수보다 우선한다. 다음 명령은 `examples/koel-reference`에서 실행한다.

```bash
python3 check.py --snapshot .results/source.sqlite
```

8초 WAV의 마지막 위치는 256043이다. 검사기의 각 서버 출력에서 마지막 세 줄을 비교한다.

| 요청 | Koel PHP | Laravel Rust |
| --- | --- | --- |
| `bytes=256043-` | `206`, 마지막 1바이트 | `206`, 마지막 1바이트 |
| `bytes=256044-` | `200`, 전체 파일 | `416`, `bytes */256044` |
| `bytes=256044-256044` | `416`, `bytes */256044` | `416`, `bytes */256044` |

같은 시작점인데 PHP가 다른 상태를 보낸 두 줄을 고른다. 아래 명령으로 실행 중인 이미지에서 코드를 열고 첫 비교 `$start <= $end`가 끝값을 파일 크기로 제한하는 `min()`보다 앞에 있는지 확인한다. `256044-`에서 빈 끝값을 채우면 첫 비교는 거짓이어서 전체 파일이 나간다. `256044-256044`에서는 첫 비교 후 끝값이 256043으로 낮아져 `416`이 된다. Rust는 끝값을 먼저 파일 안으로 맞춰 두 범위 모두 거절한다.

```bash
docker compose exec -T koel-php sed -n '263,289p' \
  vendor/symfony/http-foundation/BinaryFileResponse.php
```

같은 비교기는 전체 WAV와 선택한 부분 본문, 헤더, `HEAD`의 빈 본문도 확인한다. PHP 원본의 브라우저 로그인과 재생목록 관리는 공식 Koel에서 실행한다. Rust 서비스는 실습용 WAV의 파일 전송을 담당한다.

## 선택 실습 · 기존 Vue에 Rust 응답 연결하기

두 서비스를 실행하고 `check.py`로 재생목록을 준비한다. 같은 디렉터리와 셸에서 브라우저 비교를 실행하면 앞서 내보낸 포트가 적용된다. 설치된 Chrome과 Node.js 20 이상이 필요하다. `node --version`으로 버전을 확인한다. 이 테스트는 Playwright의 요청 가로채기를 사용한다. Koel PHP에 원래 서명 URL을 `HEAD`로 확인해 승인을 받은 요청만 Rust `/play`로 보내고, 파일 응답을 원래 Vue 페이지에 전달한다. [Playwright 요청 가로채기 문서](https://playwright.dev/docs/network#handle-requests)

```bash
npm install --no-save --no-package-lock playwright-core@1.65.2
node browser-check.mjs
```

PHP 전송과 Rust 전송을 각각 사용한 새 브라우저에서 `Migration Lab`을 열고 8초 음원을 재생한다. 재생 위치를 5.5초로 옮겨 탐색이 끝났을 때의 시각을 읽고, 재생 시각이 거기서 0.2초 이상 더 진행했을 때 두 시각을 출력한다. Rust가 브라우저의 Range 요청에 `206`을 반환한 것과, 서명이 빠진 요청은 PHP 단계에서 `401`로 끝난 것도 출력한다.

실습을 마치면 `examples/koel-reference`에서 아래 명령을 실행한다. PHP 컨테이너 안의 실습 DB와 이미지·검색 인덱스용 익명 볼륨이 지워진다. 호스트의 `.results/source.sqlite`는 남는다.

```bash
docker compose down -v
cd ../koel-rust
docker compose down
```
