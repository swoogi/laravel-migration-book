# 10장 Laravel Rust 범위 응답 실습

Laravel Rust 0.1.3의 파일 응답에서 `GET`, `HEAD`, 단일 바이트 범위를 비교한다. 빌드 중 8초짜리 합성 WAV를 만든다. `/play`가 이 파일을 전송하고 `/`은 브라우저의 기본 오디오 플레이어를 표시한다.

## 실행

예제 저장소 루트에서 다음 명령을 실행한다. 첫 빌드에는 컨테이너 이미지 레지스트리와 Cargo 크레이트 저장소에 대한 접속이 필요하다.

```bash
cd examples/koel-rust
docker compose up -d --build
curl --retry 5 --retry-connrefused -fsSI http://127.0.0.1:18090/play
python3 -B verify_stream.py
```

검증기는 전체 파일의 일치, 닫힌 범위와 열린 범위 및 접미 범위의 부분 본문, 빈 `HEAD` 본문, 그리고 범위를 충족할 수 없을 때의 `416`과 `Content-Range`를 확인한다. 브라우저에서는 `http://127.0.0.1:18090/`을 열어 8초짜리 음원을 재생하고 슬라이더로 탐색한다.

런타임은 호스트의 `127.0.0.1`에만 연결된다. 포트가 이미 사용 중이면 `KOEL_RUST_PORT`를 지정한다. 다른 포트를 사용한 경우 검증기에도 전체 URL을 전달한다.

```bash
KOEL_RUST_PORT=28090 docker compose up -d
python3 -B verify_stream.py http://127.0.0.1:28090/play
```

10장의 파일 끝 실험에서는 먼저 Rust에 세 범위를 차례로 보낸다. 마지막 위치는 256043이다. 각 응답의 상태와 `Content-Range`를 적는다. 주소의 포트는 실행 중인 Rust 서비스에 맞춘다.

```bash
for byte_range in 256043- 256044- 256044-256044; do
  curl -sS -D - -o /dev/null -H "Range: bytes=$byte_range" \
    http://127.0.0.1:18090/play
done
```

첫 요청은 마지막 1바이트에 대해 `206`을, 다음 두 요청은 `416`과 `bytes */256044`를 반환한다. PHP에서는 끝을 생략한 둘째 요청에 전체 파일이 오는지 확인해 보자. 같은 파일을 호스트에 만들 때는 이 디렉터리에서 `python3 generate_fixture.py /tmp/tone.wav`처럼 출력 경로를 지정한다. 원본에 연결할 파일의 생성 위치와 공동 비교기 실행 명령은 이웃 디렉터리에 있다. [Koel PHP 시작 및 비교](../koel-reference/README.md)

실습을 마치면 같은 디렉터리에서 `docker compose down`으로 컨테이너와 전용 네트워크를 정리한다.

## 선택 실습 · 에이전트가 고칠 응답 준비하기

6장에서는 이 디렉터리를 별도 위치에 복사하고 `git apply content-type-regression.patch`를 실행한다. 패치는 합성 WAV의 미디어 타입을 `application/octet-stream`으로 바꾼다. 복사본을 프로젝트 `koel-agent-lab`과 포트 `28091`로 시작하면 기존 실습과 독립적으로 비교할 수 있다.

```bash
KOEL_RUST_PORT=28091 docker compose -p koel-agent-lab up --build -d
curl --retry 10 --retry-connrefused -fsSI http://127.0.0.1:28091/play
python3 -B verify_stream.py http://127.0.0.1:28091/play
```

`verify_stream.py`는 `audio/wav`를 기대하므로 종료 상태 `1`을 반환한다. `src/main.rs`에서 형식을 복구한 뒤 같은 명령으로 재빌드하고 여섯 검사가 통과하는지 확인한다. 마치면 복사본에서 `docker compose -p koel-agent-lab down`을 실행한다.
