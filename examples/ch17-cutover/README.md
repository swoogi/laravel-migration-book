# 17장 서비스 전환과 롤백 실습

4장의 Laravel PHP와 Laravel Go 주문 조회를 동일한 Compose 프로젝트의 별도 컨테이너에서 실행한다. 호스트는 `127.0.0.1:18217`의 게이트웨이로만 요청한다. 게이트웨이는 주문 조회 응답에 활성 서비스 이름을 `X-Lab-Backend`로 표시한다.

`POST /lab/notes`는 실습용 주문 기록을 게이트웨이의 SQLite 원장에 저장한다. 여기서 `php`와 `go`는 원장 안의 두 논리 구획이다. 주문 조회 서비스에는 원장 쓰기나 운영 DB 복제가 포함돼 있지 않다. 게이트웨이에서 쓰기 허용 상태와 현재 구획을 한 트랜잭션으로 검사하므로, 이 원장에 한해 쓰기 정지와 되돌림 조건을 실습한다. [Compose 네트워크](https://docs.docker.com/compose/how-tos/networking/) · [SQLite 트랜잭션](https://www.sqlite.org/lang_transaction.html)

## 시작과 정상 전환

저장소 루트에서 예제를 시작한다. macOS에서는 Colima에 연결한 터미널, Windows에서는 Docker에 연결한 WSL2 Ubuntu 터미널에서 실행한다. 새 프로젝트에서는 활성 서비스가 PHP이고, 쓰기 창은 열려 있으며 두 구획이 비어 있다.

```bash
cd examples/ch17-cutover
docker compose up --build -d --wait
dc() { docker compose exec -T gateway python /app/gateway.py "$@"; }
base=http://127.0.0.1:18217
dc status
curl -si "$base/api/orders/42"
```

`dc`는 현재 셸에서 실습용 명령을 짧게 입력하기 위한 함수다. `healthy`에서 두 서비스가 `true`인지, 응답에서 `X-Lab-Backend: php`와 주문 `42`의 `paid`가 보이는지 확인한다. 쓰기를 먼저 정지하고 Go로 바꾼다. `curl`의 두 번째 요청으로 없는 주문의 `404` 응답도 확인한다.

```bash
dc freeze
dc switch go
curl -si "$base/api/orders/42"
curl -si "$base/api/orders/999"
```

쓰기 정지 중에는 두 원장이 같으므로 `dc switch php`로 즉시 돌아갈 수 있다. 확인 후 `dc switch go`를 다시 실행하고 다음 실습으로 이어 간다. 두 프레임워크의 고정 주문 응답은 같아서 활성 서비스를 판단할 때는 `X-Lab-Backend`도 함께 확인한다.

## 쓰기가 발생한 뒤 되돌리기

쓰기 창을 열어 합성 기록을 추가한 뒤 다시 닫고 상태를 확인한다. 같은 ID와 본문을 다시 보내는 경우 기존 기록을 반환한다.

```bash
dc resume go
curl -si -H 'Content-Type: application/json' \
  --data '{"id":"note-001","text":"Delivery time confirmed"}' \
  "$base/lab/notes"
dc freeze
dc status
dc switch php
```

Go에서만 성공한 쓰기가 있으면 `ledgers_match`가 `false`이고 `dc switch php`는 종료 코드 `2`와 함께 차단한다. 활성 서비스는 Go에 남는다. 이 실습의 기록은 ID로 식별하는 추가 전용 값이다. 쓰기가 멈춘 상태에서 Go에만 있는 값을 PHP 구획에 복사하고 일치 여부를 확인한다. 대상에 충돌하거나 별도로 추가된 ID가 있으면 복사도 멈춘다.

```bash
dc reconcile php && dc switch php
dc status
curl -si "$base/api/orders/42"
curl -si "$base/lab/notes"
```

`active`가 `php`, `writes`가 `frozen`, `ledgers_match`가 `true`인지 본다. 두 응답이 모두 `200`이고 `X-Lab-Backend: php`를 표시해야 한다. 주문 본문에서 `42`와 `paid`, 메모 본문에서 `note-001`과 `Delivery time confirmed`를 확인한다. 전환이 거부되거나 확인값이 다르면 쓰기를 정지한 채 조사한다.

모두 확인한 뒤 PHP의 쓰기를 다시 연다.

```bash
dc resume php
```

`resume`은 대상 서비스의 `/up`과 현재 활성 서비스를 확인한다. PHP 복귀가 거부된 상태에서 `dc resume php`를 실행하면 종료 코드 `2`가 나오고, Go의 메모 쓰기는 계속 `503`을 반환한다.

## 자동 검증과 정리

새 상태 볼륨으로 시작했다면 수동 전환 대신 `python3 verify.py`로 같은 과정과 게이트웨이 재시작을 검증할 수 있다. Compose 프로젝트 이름을 직접 지정하여 실행했다면 검사기에도 `--project`로 전달한다. `CH17_PORT`를 바꿨다면 `--url`에도 같은 포트를 사용한다. 검증기는 실습 후 PHP를 활성 서비스로 두고 두 원장에 기록이 남은 상태로 끝난다.

`docker compose down`으로 컨테이너와 네트워크를 정리한다. 다시 시작하면 명명된 볼륨에 남은 활성 서비스와 기록을 읽는다. 빈 상태부터 실습할 때만 `docker compose down --volumes`를 사용한다. 마지막 명령은 이 프로젝트의 활성 서비스 설정과 기록을 삭제한다. [Docker Compose down](https://docs.docker.com/reference/cli/docker/compose/down/)

## Repeat the automated check in a fresh project

After the manual run, execute `docker compose down` in `examples/ch17-cutover`. The manual ledger stays in its named volume. Open another terminal in the same directory. Set `CH17_PORT` to a free port. The fresh project gets an empty ledger, and the checker uses the same project and port for its restart and HTTP checks.

수동 실습 기록을 보존하고 자동 검사를 반복하려면 다른 터미널의 같은 예제 디렉터리에서 새 프로젝트를 시작한다.

```bash
project="ch17-check-$(date +%s)"
export CH17_PORT=38217
docker compose -p "$project" up --build -d --wait &&
python3 verify.py --project "$project" --url "http://127.0.0.1:$CH17_PORT"
```

Expect `Reconciliation retained the note on PHP; route and writes were restored`. To discard only this automated run, remove its project and volume in the same terminal.

```bash
docker compose -p "$project" down --volumes
unset CH17_PORT
```

To check the manual record, return to the first terminal and run `docker compose up -d --wait`. Run `docker compose exec -T gateway python /app/gateway.py status`. Both `note_ids` lists still contain `note-001`, PHP is active, and writes are open. Run `docker compose down` to stop and retain that ledger.
