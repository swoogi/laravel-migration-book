# 4장 첫 실행 검증

2026-12-03에 macOS Apple Silicon의 Colima에서 두 컨테이너를 빌드하고 요청을 비교했다. Docker 클라이언트는 29.2.1, Colima 안의 Linux `aarch64` 엔진은 28.4.0, Compose는 5.0.2였다.

## 격리한 실습 실행

`examples/ch04-first-run`에서 검증용 Compose 프로젝트 이름과 포트를 지정했다. 기본 예제에서 공개하는 포트는 `18081`과 `18082`다.

```bash
export SOURCE_PORT=28081 TARGET_PORT=28082
docker compose -p laravel-migration-ch04-verification config -q
docker compose -p laravel-migration-ch04-verification up --build --wait
docker compose -p laravel-migration-ch04-verification ps
```

두 컨테이너가 `/up` 요청에 응답했고 `healthy` 상태가 됐다. PHP 컨테이너에서 `PHP_VERSION`과 `Illuminate\Foundation\Application::VERSION`을 조회해 `8.5.13 / 13.45.0`을 확인했다. Go 바이너리의 `go version -m`은 `go1.27.4`를 표시했다. `go.mod`는 `go.laravel.com v0.1.1`을 고정하고 Docker 빌드가 `-mod=readonly`로 모듈 파일을 사용했다.

| 서비스 | 요청 | HTTP 상태 | 미디어 타입 | JSON |
| --- | --- | --- | --- | --- |
| PHP | `/api/orders/42` | 200 | `application/json` | `{"id":42,"status":"paid"}` |
| PHP | `/api/orders/999` | 404 | `application/json` | `{"error":"order_not_found"}` |
| Go | `/api/orders/42` | 200 | `application/json` | `{"id":42,"status":"paid"}` |
| Go | `/api/orders/999` | 404 | `application/json` | `{"error":"order_not_found"}` |

## 비교 검사

저장소 루트에서 5장의 비교 도구에 같은 포트를 지정했다.

```bash
python3 examples/ch05-compare/compare.py \
  --source http://127.0.0.1:28081 --target http://127.0.0.1:28082
```

네 요청에서 모두 `PASS`를 출력하고 코드 `0`으로 종료했다. `--target http://127.0.0.1:28082/missing`으로 실행하면 Go의 정상 주문 확인은 예상 상태 `200`과 실제 상태 `404`의 차이로 실패했다. 없는 주문 확인은 상태가 `404`여도 `error` 대신 `message` 키가 들어 있어 실패했다. PHP 두 요청은 통과했고, 비교 도구는 코드 `1`을 반환했다.

원고의 기본 프로젝트·포트인 `18081`과 `18082`에서도 빌드·상태 점검과 같은 비교를 다시 실행했다. 정상 비교는 네 건 모두 통과했고, 대상 경로에 `/missing`을 넣은 비교는 같은 두 건의 차이와 코드 `1`을 반환했다. 실습 뒤 기본 프로젝트의 컨테이너와 네트워크가 제거된 것을 확인했다.

## 실패와 정리

5장에 추가된 입력을 검수하며 같은 PHP·Go 이미지로 임시 컨테이너 두 개를 시작해 `42`, `999`, `042`를 각각 조회했다. 양쪽 모두 `42`는 숫자 ID가 든 `200`, `999`와 `042`는 `404`와 `order_not_found`를 반환했다. Go의 잘못된 경로에서 확인한 일반 오류 본문은 `{"message":"Not Found"}`였다. 이 실행에서 확인한 여섯 응답 중 기본 비교기에 등록된 식별자는 `42`와 `999`다.

첫 빌드에서 PHP의 `/up`은 성공했으나 주문 라우트는 `500`을 반환했다. Laravel HTTP 커널을 컨테이너 안에서 직접 호출해 부트스트랩의 예외 처리기 바인딩 누락을 확인했다. 기본 `withMiddleware()`와 `withExceptions()`를 등록하고 재빌드한 뒤 네 요청을 다시 검증했다. 이 결과를 근거로 원고에서 `/up` 확인과 API 동작 확인을 각각 안내한다.

`order-api about`과 `order-api --version` 호출은 이 Go CLI에서 코드 `2`로 종료했다. 위 버전 확인에는 빌드된 바이너리의 메타데이터를 사용했다.

```bash
docker compose -p laravel-migration-ch04-verification down
docker compose -p laravel-migration-ch04-verification ps -aq
```

`down` 뒤 검증 컨테이너와 네트워크가 제거됐고 두 공개 포트에 연결할 수 없었다.

4차 검토본의 배포 예제로 macOS Colima에서 5장의 비교기를 다시 실행했다. PHP와 Go 모두 주문 42에 `200`, 주문 999에 `404`를 반환했고 네 건의 미디어 타입과 JSON 필드 검사를 통과했다.

## Windows WSL2

Ubuntu 26.04.1 LTS의 `linux/amd64` Docker Engine에서 고정 이미지로 PHP와 Go를 빌드하고 기본 포트 `18081`과 `18082`에 기동했다. 5장의 `compare.py`에서 두 구현 모두 주문 `42`는 `200`, 주문 `999`는 `404`였고 JSON 검사 네 건을 통과했다. Windows의 `curl.exe`로 두 포트의 주문 `42`를 조회했을 때도 각각 `200`이었다.

### 5장 주문 비교 · KO-1.0.0

2026-12-04에 `ee75036`의 출간용 PDF에 첨부된 `KO-1.0.0` ZIP을 WSL2 Ubuntu 홈에 풀고 실행했다. 기본 포트 `18081`·`18082`에서 `compare.py`의 네 건이 통과했다. 대체 포트 `28081`·`28082`에서도 `--source`와 `--target`을 지정해 같은 결과를 확인했다.

| 입력 | PHP | Go |
| --- | --- | --- |
| `/api/orders/42` | `200`, `{"id":42,"status":"paid"}` | `200`, 같은 JSON |
| `/api/orders/999` | `404`, `{"error":"order_not_found"}` | `404`, 같은 JSON |
| `/api/orders/042` | `404`, `{"error":"order_not_found"}` | `404`, 같은 JSON |

`--target http://127.0.0.1:18082/missing`으로 바꾸자 PHP 두 건은 통과했고 Go 두 건은 실패했다. 42번은 기대한 `200` 대신 `404`였고, 999번은 HTTP 상태가 같았으나 본문이 `{"message":"Not Found"}`였다. 검사기는 코드 `1`로 종료했다. 원래 주소로 돌아가고 비교기 사본에 `042`를 추가한 실행에서는 여섯 건이 통과했다.

## Colima에서 4장의 포트 설정을 5장까지 재사용하기

2026-12-04에 macOS Colima에서 Docker Engine 28.4.0과 Compose 5.0.2로 확인했다. 기본 포트와 대체 포트는 별개 Compose 프로젝트로 기동했다. 첫 실행에는 두 변수를 해제했고, 두 번째에는 `export SOURCE_PORT=28081 TARGET_PORT=28082`를 적용했다. 두 서비스가 모두 `healthy`가 된 뒤 같은 터미널에서 4·5장의 명령을 실행했다. 한국어판과 영어판의 해당 명령 블록이 같은지도 확인했다.

| 실행 방법 | 기본 포트 18081·18082 | 대체 포트 28081·28082 |
| --- | --- | --- |
| 4장 직접 조회 | 양쪽에서 42는 200, 999는 404 | 같은 결과 |
| 5장 본문의 두 주소 옵션 | 4 PASS, 종료 0 | 4 PASS, 종료 0 |
| 수정한 비교기를 옵션 없이 실행 | 4 PASS, 종료 0 | 4 PASS, 종료 0 |
| 대상 주소에 `/missing` 추가 | PHP 2 PASS, Go 2 FAIL, 종료 1 | 같은 결과 |
| 추가 입력 `042` | 양쪽 모두 404와 `order_not_found` | 같은 결과 |

기존 공용 ZIP `v1.0.0`에서 비교기를 추출해 5장 본문의 명시적 주소 옵션으로도 실행했다. 두 포트 조합에서 정상 비교는 각각 네 건을 통과했다. 두 조합 모두 잘못된 대상 경로에서 42번은 예상과 다른 상태 `404`, 999번은 예상과 다른 본문 `{"message":"Not Found"}`를 발견하고 종료 코드 `1`을 반환했다. 각 실행이 끝난 뒤 해당 Compose 프로젝트를 정리했다.
