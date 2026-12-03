# 6장 Koel 파일 응답 검증

2026-12-03에 macOS Apple Silicon의 Colima에서 검증했다. Docker 서버는 `linux/aarch64`, Engine 28.4.0, Compose 5.0.2였다. 10장의 Rust 예제를 임시 디렉터리에 복사하고 별도 Compose 프로젝트와 포트 `28091`로 실행했다.

| 상태 | 입력과 관찰값 |
| --- | --- |
| 제공 패치 적용 | `HEAD /play`는 `200`과 `application/octet-stream`을 반환했다. `verify_stream.py`는 첫 `GET`에서 기대한 `audio/wav`와 다르다고 출력하고 코드 `1`로 종료했다. |
| 패치 역적용과 재빌드 | `HEAD /play`는 `200`과 `audio/wav`를 반환했다. 같은 검증기로 전체 `GET`, `HEAD`, 닫힌·열린·접미 범위, 파일 끝을 벗어난 범위까지 여섯 건을 통과했다. |

실행 검증에서는 패치를 역적용해 수동으로 수정 결과를 확인했다. 처음에 제공한 WAV와 검증기는 두 실행에서 동일했다. [실습 안내](../examples/koel-rust/README.md)

## 에이전트에게 같은 회귀 수정을 맡긴 실행

같은 날 Colima의 별도 복사본에서 제공 패치를 적용한 뒤 Codex가 실패 원인을 조사하고 구현을 직접 편집했다. 프로젝트는 `book-r3-agent`, 포트는 `29191`이었다. `HEAD /play`의 상태는 `200`, 타입은 `application/octet-stream`이었다. 검사기는 첫 GET에서 `audio/wav`를 기대해 코드 `1`로 종료했다.

에이전트가 Rust 라우트와 검사기에서 미디어 타입을 찾고 `src/main.rs`의 `content_type` 인수 한 곳을 `audio/wav`로 수정했다. 재빌드한 컨테이너에서 같은 주소를 요청하자 HEAD는 `200`, `audio/wav`, 빈 본문을 돌려줬다. 같은 검사기의 전체 GET(256,044바이트), HEAD, 닫힌·열린·접미 범위, 파일 끝 범위 검사가 여섯 건 모두 통과했다. 변경 전후 `verify_stream.py`와 `generate_fixture.py`의 SHA-256도 각각 일치했다. 편집은 실습 복사본에서 수행했고 확인 후 컨테이너를 정리했다.

4차 검토본의 배포 예제 복사본에 같은 패치를 적용했다. 첫 GET에서 미디어 타입 차이로 검사가 실패했고, 패치를 역적용하고 재빌드하자 같은 여섯 검사가 모두 통과했다.
