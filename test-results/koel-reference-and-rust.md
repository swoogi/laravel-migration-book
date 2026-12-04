# Koel 원본과 Laravel Rust 재생 검증

2026-12-03에 macOS Apple Silicon에서 실행했다. 컨테이너 환경은 Colima Linux `aarch64`, Docker Engine 28.4.0, Docker Compose 5.0.2였다. 브라우저는 Chrome 158.0.8127.91, 자동화는 Playwright Core 1.65.2였다.

| 항목 | 검증한 버전과 값 |
| --- | --- |
| Koel 원본 | v10.0.0, 커밋 `1cd9caa89911ddf6d781d5bed38111158c590b45` |
| PHP | 공식 Koel Docker 이미지, PHP 8.4.27 |
| 대상 | Laravel Rust 0.1.3, Rust 1.99.0 컨테이너 빌드 |
| 음원 | 합성 PCM WAV, 8초, 256,044바이트 |
| 음원 SHA-256 | `f2293b876a2330935e2283f32ec1cf1fdf90bbb705cde8415f05cf708de3f27a` |

## 원본의 스캔과 데이터

공식 Koel 컨테이너를 `127.0.0.1:18089`에 시작하고 `koel:scan --jobs=1 --no-interaction`을 두 번 실행했다. 새 곡은 첫 스캔에서 1건, 다음 스캔에서 0건이었다. 두 번째 실행에서 변경 없는 곡이 1건이었다. 초기 기동 시에는 SQLite 연결에 MySQL 예제의 `DB_DATABASE=koel`이 남아 파일을 열지 못했다. 절대 경로를 고정한 실습용 SQLite 파일을 초기화한 뒤 다시 실행했다.

HTTP 검사는 `POST /api/me`, `GET /api/data`, `GET /api/songs`, `GET /api/playlists/{playlist}/songs`, 서명된 재생 URL을 확인했다. 원본을 중지한 동안 SQLite 파일을 복사했다. 다시 기동한 뒤 복사본을 읽기 전용으로 열어 화면의 재생목록이 연결한 곡 ID, `tone`, `/music/tone.wav`, 위치 `1`을 대조했다.

## 파일 전송과 브라우저

PHP의 서명 URL과 Rust의 `127.0.0.1:18090/play`에 같은 요청을 보냈다. 전체 본문과 1,000바이트 범위 본문은 같은 합성 음원에서 읽은 바이트와 일치했다.

| 요청 | Koel PHP | Laravel Rust |
| --- | --- | --- |
| `GET` 전체 | `200`, `audio/x-wav`, 256,044바이트 | `200`, `audio/wav`, 256,044바이트 |
| `GET bytes=1000-1999` | `206`, `bytes 1000-1999/256044`, 1,000바이트 | `206`, 같은 범위와 바이트 |
| `HEAD` | `200`, `Content-Length: 256044`, 빈 본문 | `200`, 동일 크기와 빈 본문 |
| `GET bytes=256043-` | `206`, `bytes 256043-256043/256044`, 마지막 1바이트 | `206`, 같은 범위와 바이트 |
| `GET bytes=256044-` | `200`, `Content-Range` 없음, 전체 본문 | `416`, `Content-Range: bytes */256044` |
| `GET bytes=256044-256044` | `416`, `bytes */256044` | `416`, `bytes */256044` |

별도 Rust 검사에서는 단일 열린 범위와 접미 범위도 통과했다. 실습 페이지의 오디오를 재생하고 Chrome에서 6초 부근으로 탐색했다. 첫 기동에서 IP 주소 요청이 Laravel Rust의 기본 호스트 검사로 `400`이 됐고, Compose의 `APP_URL`을 호스트에 맞춘 뒤 검사했다.

`examples/koel-reference`에서 `node browser-check.mjs`를 실행했다. 기존 Vue에서 로그인, `Migration Lab` 열기, WAV 재생, 5.5초 탐색이 PHP 파일 전송과 Rust를 연결한 시험 브라우저에서 각각 통과했다. 테스트 브라우저는 원래 서명 URL을 PHP에 `HEAD`로 확인하고, 승인한 경우 Rust에 Range를 전달했다. Rust는 `bytes=0-`에 `206`을 반환했다. 서명 없는 요청은 PHP에서 `401`로 처리됐고 Rust 전달 횟수는 증가하지 않았다. 이 연결은 테스트 브라우저와 단일 합성 파일에 적용된다.

개정 원고의 판정을 확인하며 새 프로젝트 `book-r3-php`와 `book-r3-rust`에서 한 곡을 스캔하고 HTTP 비교기와 브라우저 검사를 다시 실행했다. 파일 끝 요청은 PHP `200`, Rust `416`으로 다시 구분됐고, 두 Vue 실행의 5.5초 탐색, Rust의 `bytes=0-` 응답과 서명 없는 요청의 PHP 거부를 확인했다.

## 경계 요청과 탐색 후 재생 재검증

개정 실습은 사용자 홈 아래에 새 작업 사본을 두고 Compose 프로젝트 `book-r4-proof-koel-php`(29589)와 `book-r4-proof-koel-rust`(29590)에서 실행했다. 두 번의 스캔에서 추가·변경/유지 건수는 1/0, 0/1이었다. 서명 URL 발급, SQLite 복사본의 곡 ID·경로·위치 1, Rust 단독 검사 여섯 건과 공동 검사기의 각 서버 여섯 요청이 통과했다. 중간 구간을 내려받아 대조한 출력은 `1000 True`였다. 이 합성음의 80바이트 주기 때문에 같은 길이의 구간을 80바이트 뒤로 옮겨도 바이트가 같은 한계도 확인했다.

고정 Koel 이미지에서 Symfony 7.4.23의 `BinaryFileResponse.php` 267~289행을 읽고 위 표의 마지막 세 요청을 대조했다. 열린 끝을 채운 뒤 `$start <= $end`를 먼저 검사해 `256044-`만 범위 분기를 건너뛴다. Rust 빌드의 `http-range-header` 0.4.2는 열린 끝과 닫힌 끝을 파일 크기에 맞춘 다음 역전된 범위를 거부한다. 세 요청을 보내 얻은 응답은 순서대로 PHP `206/200/416`, Rust `206/416/416`이었다.

브라우저 검사에 같은 두 포트를 지정해 원본 Vue에서 재생했다. 아래 수치는 Chrome이 탐색을 마친 뒤 읽은 첫 재생 시각과 0.2초 이상 전진한 뒤 다시 읽은 시각이다. 소수점 셋째 자리까지 표시했다.

| 전송 경로 | 첫 재생 시각 | 다음 재생 시각 |
| --- | --- | --- |
| Koel PHP | 5.500초 | 5.705초 |
| PHP 승인 후 Rust | 5.500초 | 5.709초 |

Rust가 `bytes=0-`에 `206`을 반환했고 서명 없는 요청은 PHP `401`에서 끝났다. 음성 파일과 브라우저 검사의 입력을 유지하고 검사 사본에서 탐색 직후 `playbackRate`만 0으로 만든 대조 실험에서는 `paused=false`, `seeking=false`인데도 재생 시각이 전진하지 않아 10초 뒤 검사에 실패했다. SQLite 복사본을 하나 더 만들어 위치만 99로 바꿨을 때는 `Expected playlist position 1, got 99`로 중단했다.

대상 계정·라이브러리 데이터 이전, 운영 요청 전달, 여러 곡의 승인과 파일 식별자 연결은 별도 검증 대상이다. [원본 재현 절차](../examples/koel-reference/README.md) · [Rust 재현 절차](../examples/koel-rust/README.md)

## 포트를 바꾼 독자 경로

2026-12-03에 macOS 27.0.1의 Colima 0.10.3에서 기본 포트와 대체 포트로 각각 새 실습 DB를 만들고 한 곡을 스캔했다. PHP와 Rust를 기동한 뒤 `examples/koel-reference`에서 공동 비교기를 실행했다.

| 서버가 열린 포트(PHP / Rust) | 셸 설정과 실행 | 관측값 |
| --- | --- | --- |
| 18089 / 18090 | 두 포트 변수를 해제하고 `python3 check.py` 실행. 두 값을 빈 문자열로 설정한 뒤 같은 명령을 다시 실행 | 두 번 모두 PHP 6건, Rust 6건 통과 |
| 28089 / 28090 | `export KOEL_PHP_PORT=28089 KOEL_RUST_PORT=28090` 후 `python3 check.py` 실행 | 기본 포트의 두 서비스를 내린 상태에서 12건 통과 |
| 28089 / 28090 | 변수 값을 각각 1과 2로 둔 뒤 `--php http://127.0.0.1:28089`와 `--rust-play http://127.0.0.1:28090/play`를 지정 | 12건 통과. PHP만 옵션으로 지정하고 Rust는 환경변수로 선택한 경우도 12건 통과 |

두 포트 조합에서 스냅숏의 곡과 위치 1을 확인했다. 변경 포트에서 Node.js 25.6.0과 Chrome 158로 `node browser-check.mjs`를 실행하자 5.5초 탐색 후 PHP 전송은 5.703초, Rust 전송은 5.704초까지 재생됐다. Rust의 `bytes=0-` 응답은 206이었고 서명 없는 요청은 PHP 401에서 멈췄다.

각 실행 뒤 PHP 디렉터리에서 `docker compose down -v`, Rust 디렉터리에서 `docker compose down`을 실행했다. `docker volume inspect`로 PHP가 사용한 익명 볼륨 두 개가 제거됐음을 확인했다. 호스트에 남은 두 SQLite 복사본에서는 각각 `tone`을 읽을 수 있었다.

## Windows WSL2

원본에서 8초 WAV 한 곡을 스캔하고 재생목록을 만들었다. SQLite 복사본에서 재생목록과 곡 ID, 위치 `1`이 API 응답과 일치했다. `check.py --snapshot .results/source.sqlite`에서 전체 및 부분 본문, 빈 `HEAD` 응답, 파일 끝의 세 범위를 확인했다. `bytes=256044-`에 PHP는 `200`과 전체 256,044바이트를, Rust는 `416`과 `Content-Range: bytes */256044`를 반환했다. Rust 전용 검사 여섯 건도 통과했다.

Ubuntu의 Linux용 Chrome 158.0.8127.107과 Playwright Core 1.65.2에서 기존 Vue로 두 전송 경로를 확인했다. 5.500초로 탐색한 뒤 PHP는 5.708초, Rust에 연결한 쪽은 5.705초까지 재생이 진행됐다. Rust는 브라우저의 Range 요청에 `206`을 반환했고, 서명이 빠진 요청은 PHP에서 `401`로 끝났다.

### 10~11장 대체 포트 · KO-1.0.0

2026-12-04에 `ee75036`의 출간용 ZIP에서 기본 포트와 대체 포트로 각각 새 Koel DB를 만들었다. 기본 포트 `18089`·`18090`에서는 포트 변수를 설정하지 않은 경우와 둘 다 빈 문자열로 준 경우에 공동 검사 12건이 각각 통과했다. 다음 대체 포트 검사는 기본 포트의 두 서비스를 내린 상태에서 수행했다.

| `28089`·`28090`의 주소 선택 | 관측값 |
| --- | --- |
| `KOEL_PHP_PORT=28089 KOEL_RUST_PORT=28090` | SQLite 복사본에서 곡 위치 `1`, PHP 6건과 Rust 6건 통과 |
| 두 환경변수에 `1`과 `2`를 주고 `--php`와 `--rust-play`에 대체 포트 지정 | 옵션의 주소에서 12건 통과 |
| `--php`에 `28089`를 지정하고 `KOEL_RUST_PORT=28090` 사용 | 12건 통과 |

파일 끝 세 요청의 상태는 PHP `206/200/416`, Rust `206/416/416`이었다. Linux용 Chrome 158.0.8127.107로 같은 포트에서 원래 Vue를 열었을 때 5.500초 탐색 뒤 재생 시각은 PHP 5.713초, Rust 5.701초까지 진행됐다. Rust는 브라우저의 `bytes=0-`에 `206`을 반환했고, 서명 없는 요청은 PHP에서 `401`로 끝났다. Windows의 `curl.exe`로 `28089`의 첫 화면과 `28090/play`에 접속했을 때도 둘 다 `200`이었다.
