# 17장 전환과 롤백 검증 기록

2026-12-03 macOS의 Colima에서 검증했다. Docker Engine 28.4.0, Compose 5.0.2를 사용했다. 엔진 플랫폼은 `linux/aarch64`이고 CPU 4개가 할당돼 있었다. 격리한 Compose 프로젝트 `laravel-migration-ch17-verify`에서 4장의 Laravel PHP와 Laravel Go 이미지를 빌드하고 Python 게이트웨이와 함께 실행했다. 게이트웨이 포트는 `127.0.0.1:18217`이다.

```bash
cd examples/ch17-cutover
docker compose config --quiet
docker compose -p laravel-migration-ch17-verify up --build -d --wait
python3 verify.py --project laravel-migration-ch17-verify
docker compose -p laravel-migration-ch17-verify down --volumes
```

검증기는 종료 코드 `0`을 반환했다.

원고에 추가한 상태표를 대조하면서 별도의 빈 프로젝트 `book-r3-cutover`와 루프백 포트 `29217`에서 검증기를 다시 실행했다. 정지 후 전환, 쓰기 없는 복귀, 새 메모와 재시도, 재시작 뒤 복귀 차단, 재조정 후 복귀까지 통과했다.

편집 검수에서는 별도의 새 Compose 프로젝트에서 `CH17_PORT=28217`과 검사기의 `--url http://127.0.0.1:28217`을 사용해 같은 순서를 한 번 더 실행했다. 검사기는 종료 코드 `0`을 반환했고 검수 프로젝트와 상태 볼륨을 정리했다.

| 확인 | 관측 결과 |
| --- | --- |
| 최초 요청과 서비스 준비 상태 | 두 업스트림의 `/up`과 게이트웨이 상태 검사가 통과했다. 주문 `42`는 PHP의 `200` 응답, JSON `{"id": 42, "status": "paid"}`였다. |
| 쓰기 정지와 전환 | 쓰기 창이 열린 상태에서는 전환이 종료 코드 `2`로 차단됐다. 정지 후 기록 요청은 `503`이었다. Go로 바꿨을 때 `42`는 동일한 `200`, `999`는 `404`였다. |
| 쓰기 없는 복귀 | 쓰기 정지 상태에서 Go에서 PHP로 되돌렸고 주문 응답의 `X-Lab-Backend`가 `php`로 바뀌었다. |
| 성공한 새 쓰기와 재시도 | Go를 다시 활성화했다. `note-001` 쓰기는 `201`, 같은 ID와 본문의 재시도는 `200`, 본문을 바꾼 재시도는 `409`였다. |
| 재시작과 복귀 차단 | 게이트웨이를 재시작해도 Go가 활성 상태였고 쓰기 창은 닫혀 있었다. `note-001`이 Go 구획에 남아 있을 때 PHP 복귀는 종료 코드 `2`였으며 주문 응답은 계속 Go를 가리켰다. |
| 기록을 대조한 복귀 | 원장을 대조하고 PHP 구획에 누락된 기록을 반영했다. 전환 뒤 PHP에서 같은 ID와 본문을 조회하고 쓰기를 다시 열었다. |
| 정리 | 검증 프로젝트의 컨테이너, 네트워크, 실습 상태 볼륨이 제거됐다. |

이 검증은 합성 기록의 두 논리 구획을 한 SQLite 파일에서 구현한 실습이다. 운영 DB 복제, PHP·Go 자체의 쓰기 호환성, 여러 게이트웨이 사이의 원자적 전환, 장시간 실행되는 요청의 종료 조건은 별도 검증 대상이다.

4차 검토본의 배포 예제를 macOS Colima의 새 프로젝트에서 재실행했다. 쓰기 정지 중 전환과 즉시 복귀, 재시작 뒤 기록 유지, 원장이 다를 때 복귀 거절, 기록 대조 후 PHP 복귀와 쓰기 재개를 다시 확인했다.

## 복귀가 거부됐을 때 쓰기 정지 확인

2026-12-03에 Colima의 빈 프로젝트 `book-r5-c17-own`을 포트 `34893`에서 실행했다. `python3 verify.py --project book-r5-c17-own --url http://127.0.0.1:34893`의 종료 코드는 `0`이었다. Go에서만 메모가 저장된 채로 게이트웨이를 재시작하자 `switch php`와 그 뒤의 `resume php`가 각각 코드 `2`로 끝났다. 첫 명령은 원장 차이, 둘째는 현재 활성 서비스가 Go라는 이유였다. 메모를 다시 쓰자 Go 헤더와 HTTP `503`이 나왔다.

이어서 두 구획 모두에 `note-001`이 있는 상태에서 쓰기를 정지하고 Go를 활성화했다. `reconcile php` 결과가 `ledgers_match=true`인 것을 확인한 뒤 이 프로젝트의 `source-php`를 중지했다. PHP의 `/up` 점검이 실패해 `switch php`, `resume php`는 모두 코드 `2`로 끝났다. 상태는 `active=go`, `writes=frozen`이었다. 메모 쓰기는 HTTP `503`과 `writes_frozen`을 반환했다.

PHP를 다시 시작해 상태 점검이 통과한 뒤 전환했다. 상태는 `php / frozen`, 원장은 일치했고 두 조회 모두 HTTP `200`과 `X-Lab-Backend: php`를 반환했다. 주문은 `42 / paid`, 메모는 `note-001 / Delivery time confirmed`였다. 그 뒤 실행한 `resume php`에서 `writes=open`을 확인했다.

## Windows WSL2

빈 상태 볼륨으로 게이트웨이와 두 원본 서비스를 실행하고 `python3 verify.py --project wsl-mig-ch17`의 종료 코드 `0`을 확인했다. 쓰기 정지 시 `503`, PHP에서 Go로 전환한 뒤 즉시 PHP로 복귀, Go에서 메모를 쓴 뒤 게이트웨이 재시작 시 기록 유지, 원장이 다른 상태에서의 복귀와 쓰기 재개 차단을 검증했다. 원장 대조 뒤 PHP에서 동일한 메모를 읽고 쓰기를 재개했다. Windows의 `curl.exe`에서도 기본 포트 `18217`의 주문 `42` 응답이 `200`과 `X-Lab-Backend: php`를 반환했다.

### PHP 원본을 중지한 상태에서의 복귀 · KO-1.0.0

2026-12-04에 `ee75036`의 출간용 ZIP으로 WSL2에서 `verify.py`를 실행해 코드 `0`을 확인했다. 이어 쓰기를 정지하고 Go로 전환한 뒤 원장이 일치하는 상태에서 `source-php`를 중지했다. `switch php`와 `resume php`는 둘 다 PHP의 `/up` 실패로 코드 `2`를 반환했다. 활성 서비스는 Go였고, 쓰기는 정지된 채로 남아 새 메모 요청이 `503`과 `writes_frozen`을 반환했다.

PHP를 다시 시작하자 복귀가 통과했다. 주문과 기존 메모를 PHP에서 각각 `200`으로 조회한 뒤 쓰기를 재개했다.

## 영문 17장 수동 기록을 보존한 자동 재검증 · macOS Colima

2026-12-04에 공개 `v1.0.0` ZIP과 Docker Engine 28.4.0, Compose 5.0.2를 사용했다. 별도 수동 프로젝트에서 원고의 순서대로 Go에 `note-001`을 쓰고, 원장이 다른 상태에서 `switch php`의 종료 코드 2를 확인했다. 기록을 맞추고 PHP에 복귀한 뒤 쓰기를 열어 상태를 저장하고 `docker compose down`으로 컨테이너를 정리했다.

새 Compose 프로젝트에 포트 38217을 지정했다. 같은 프로젝트 이름과 포트를 전달한 `verify.py`가 빈 원장에서 시작해 게이트웨이 재시작, 복귀 거부, 원장 대조와 PHP 복귀까지 통과했다. 이 자동 검사용 프로젝트와 볼륨만 지운 뒤 수동 프로젝트를 다시 시작했다. 두 차례의 `status` 출력이 바이트 단위로 일치했다. 활성 서비스는 PHP, 쓰기는 `open`이었고 두 `note_ids` 목록 모두 기존 `note-001`을 담고 있었다.
