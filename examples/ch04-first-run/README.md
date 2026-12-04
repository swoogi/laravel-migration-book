# 4장 Docker에서 원본과 대상 처음 실행하기

가상의 주문 조회 API를 두 구현에서 실행한다. 주문 `42`의 상태는 `paid`다. 두 구현의 라우트가 같은 고정 데이터를 읽으며, 인증과 데이터베이스는 이후 실습에서 다룬다.

| 서비스 | 주소 | 프레임워크와 런타임 |
| --- | --- | --- |
| `source-php` | `http://127.0.0.1:18081` | Laravel PHP 13.45.0, PHP 8.5.13 |
| `target-go` | `http://127.0.0.1:18082` | Laravel Go 0.1.1, Go 1.27.4 |

## 실행하고 응답 비교하기

저장소 루트에서 실습 폴더로 이동한다. 기본 포트가 사용 중이면 시작 전에 두 개의 빈 포트를 고른다. 예를 들어 28081번과 28082번이 비어 있다면 같은 터미널에서 `export SOURCE_PORT=28081 TARGET_PORT=28082`를 실행한다. Docker Engine에 연결된 상태에서 `docker compose up`을 실행하면 두 이미지를 빌드하고 `/up`이 응답할 때까지 기다린다. 처음 빌드할 때는 이미지 레지스트리와 PHP·Go 의존성 배포처에 연결해야 한다. [Docker Compose up](https://docs.docker.com/reference/cli/docker/compose/up/)

```bash
cd examples/ch04-first-run
docker compose up --build --wait
docker compose ps
```

이제 정상 주문과 없는 주문을 각각 요청한다. `curl -i`는 응답 상태와 헤더를 본문과 함께 표시한다.

```bash
curl -i "http://127.0.0.1:${SOURCE_PORT:-18081}/api/orders/42"
curl -i "http://127.0.0.1:${TARGET_PORT:-18082}/api/orders/42"
curl -i "http://127.0.0.1:${SOURCE_PORT:-18081}/api/orders/999"
curl -i "http://127.0.0.1:${TARGET_PORT:-18082}/api/orders/999"
```

두 구현 모두 다음 상태와 JSON을 반환한다. `Content-Type`의 미디어 타입은 `application/json`이다.

| 요청 | HTTP 상태 | JSON |
| --- | --- | --- |
| `GET /api/orders/42` | `200` | `{"id":42,"status":"paid"}` |
| `GET /api/orders/999` | `404` | `{"error":"order_not_found"}` |

`php/routes/api.php`와 `go/main.go`에서 응답을 만든다. PHP 부트스트랩과 Go 프레임워크가 각각 API 라우트에 `/api` 접두사를 붙인다. PHP는 `composer.lock`에 기록된 의존성을 설치하고, Go는 `go.mod`에 지정한 버전과 `go.sum`의 체크섬으로 빌드한다. Dockerfile은 Linux `arm64`와 `amd64` 이미지를 포함하는 인덱스 다이제스트를 가리킨다. [Laravel PHP 라우팅](https://laravel.com/php/docs/13.x/routing) · [Laravel Go 라우팅](https://laravel.com/go/docs/routing)

## 연결 문제 확인과 정리

`docker compose ps`에서 서비스 상태를 확인하고, 기동에 실패하면 `docker compose logs source-php target-go`로 원인을 조회한다. 5장의 비교기는 같은 터미널에 설정한 포트를 읽는다. 예제 루트에서 실행해 네 줄의 `PASS`를 확인한다.

```bash
cd ../..
python3 examples/ch05-compare/compare.py
```

실습을 마치면 `examples/ch04-first-run`에서 `docker compose down`을 실행한다. Compose가 이 프로젝트의 컨테이너와 네트워크를 정리한다. 같은 예제를 다시 실행할 때는 기존 빌드 캐시를 재사용할 수 있다. [Docker Compose down](https://docs.docker.com/reference/cli/docker/compose/down/)
