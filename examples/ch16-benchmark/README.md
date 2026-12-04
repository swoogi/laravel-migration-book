# 16장 성능 측정 실습

Koel 합성 WAV의 부분 응답과 BookStack 합성 문서 한 건의 읽기 경로를 각각 반복한다. Docker Compose로 사례별 원본과 대상을 준비한다. 측정에는 Python 3 표준 라이브러리를 사용한다. Koel에서 `curl`, BookStack 원본 준비에서 `openssl`이 필요하다. 처음 실행할 때는 기존 실습처럼 고정한 컨테이너 이미지와 패키지를 가져올 수 있어야 한다.

## 실행

저장소 루트에서 실습할 사례를 하나 선택한다. 다음은 BookStack 명령이다. Koel이면 첫 줄에 `workload=koel`을 지정한다. 표준 출력은 회차별 JSON Lines다. Docker 시작, 준비 확인, 요청을 마친 뒤의 컨테이너별 CPU·메모리 표본 한 번은 표준 오류에 출력한다.

```bash
workload=bookstack
sh examples/ch16-benchmark/run.sh "$workload" > "${workload}-lab.jsonl"
```

기본 설정은 3회 반복, 각 구현당 회차별 워밍업 40건, 측정 800건, 동시 작업자 4개다. `--rounds`, `--warmup`, `--requests`, `--concurrency`로 변경할 수 있다. 작업자가 앞선 요청을 마치면 다음 요청을 시작하므로 도착률이 고정되지는 않는다. 회차마다 원본과 대상의 시작 순서를 바꾼다. 기본 모드에서 작업자는 같은 HTTP 연결을 다시 쓸 수 있다. 결과의 `connection=reuse`는 이 설정을 가리킨다. 실제로 같은 TCP 연결을 쓴 요청 수는 별도로 측정해야 한다.

```bash
sh examples/ch16-benchmark/run.sh "$workload" --rounds 1 --requests 80
```

Koel을 선택했다면 연결 방식에 따른 차이도 시험할 수 있다. 아래 선택 실습은 각 요청에 `Connection: close`를 보내고 결과를 별도 파일에 저장한다.

```bash
sh examples/ch16-benchmark/run.sh koel --connection-close > koel-close-lab.jsonl
```

Koel은 `28089`와 `28090`, BookStack은 `28101`과 `28102`를 쓴다. 모두 호스트 루프백에만 공개한다. 해당 포트를 이미 사용한다면 `BENCH_KOEL_PHP_PORT`, `BENCH_KOEL_RUST_PORT`, `BENCH_BOOKSTACK_PHP_PORT`, `BENCH_BOOKSTACK_GO_PORT` 중 필요한 값만 바꾼다. `BENCH_WAIT=1`을 설정하면 두 환경을 올린 뒤 Enter 입력까지 기다린다. 다른 작업의 종료를 기다리거나 백그라운드 지표 수집을 시작할 때 쓸 수 있다. 실행이 끝나면 이 스크립트가 만든 Compose 프로젝트와 임시 실습 데이터를 정리한다.

## 결과의 의미

측정을 마친 셸에서 선택한 사례의 첫 회차를 읽는다.

```bash
head -n 1 "${workload}-lab.jsonl"
```

`workload`가 선택한 사례이고 `target`이 `php`인지 확인한다. `requests`와 `successes`가 같고 `errors`가 빈 객체여야 모든 요청이 통과한 것이다. 두 번째 줄에는 같은 입력을 새 구현에 보낸 결과가 있다.

Koel에서는 `Range: bytes=1000-1999`를 보내고 `206`, 표시한 바이트 범위, 1,000바이트 부분 본문을 검사한다. PHP 원본은 서명 URL로 음원과 사용자를 확인하며 Rust 예제는 고정한 파일을 전송한다. [Rust 이미지](../koel-rust/Dockerfile)는 `cargo build --locked`로 만든 개발 프로필 실행 파일을 사용한다. BookStack에서는 같은 합성 문서의 슬러그를 편집 계정으로 요청한다. 두 쪽에서 `200`, HTML, 테스트 문구를 확인한다. Go 응답에는 원본의 페이지 ID 확인도 포함한다. BookStack PHP는 MariaDB를 쓰며 전체 Blade 화면을 만든다. Go 예제는 원본에서 발췌해 메모리에 읽어 둔 데이터와 작은 HTML 화면을 쓴다.

- `successes`와 `errors`는 예상 상태와 본문을 충족한 수, 실패 유형별 수를 기록한다.
- `goodput_per_s`는 회차의 전체 경과 시간당 성공 요청 수다.
- `p50_ms`, `p95_ms`, `p99_ms`는 본문 수신을 마친 성공 요청의 지연 백분위다. 실패 요청은 분모와 오류 목록에서 확인한다.
- `body_bytes_min`, `body_bytes_max`는 성공 응답에서 받은 최소·최대 본문 크기다.

실습 간 수치 차이에는 인증 경로, 저장소 조회, HTML 렌더링 범위가 포함된다. 전체 애플리케이션 교체 효과를 평가하려면 실제 후보를 같은 권한·데이터·배포 범위에서 다시 비교한다. [실행 기록](../../test-results/ch16-benchmark.md)
