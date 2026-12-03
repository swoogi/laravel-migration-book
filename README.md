# Laravel PHP에서 Go와 Rust로 실습 예제

검토 PDF에 첨부된 `laravel-migration-examples-ko.zip`을 저장하고 아래 명령으로 압축을 푼다. `VERSION.txt`가 책의 판본과 일치하면 준비가 끝난다. 공개된 판본은 GitHub의 **Releases**에서 해당 판본을 열고 **Assets**에 있는 같은 이름의 ZIP을 받는다. [예제 릴리스](https://github.com/swoogi/laravel-migration-book/releases)

macOS에서는 Colima에 연결된 터미널에서 사용자 홈 아래에 예제를 푼다. Windows에서는 ZIP을 WSL2 Ubuntu의 홈 아래로 옮긴 뒤 Ubuntu 터미널에서 푼다. 아래 명령은 ZIP이 있는 디렉터리에서 실행한다.

```bash
python3 -m zipfile -e laravel-migration-examples-ko.zip .
cd laravel-migration-examples-ko
cat VERSION.txt
docker version
docker compose version
```

| 실습 | 시작할 파일 |
| --- | --- |
| 4~5장 주문 API 실행과 비교 | [주문 조회 시작하기](examples/ch04-first-run/README.md) |
| 6장 Koel 파일 응답 수정 | [Rust 실습과 미디어 타입 패치](examples/koel-rust/README.md) |
| 8~11장 Koel 원본·Rust 비교 | [PHP 원본 실행과 같은 WAV의 끝 경계 비교](examples/koel-reference/README.md) · [Rust 전송 실습](examples/koel-rust/README.md) |
| 12~15장 BookStack 원본·Go 비교 | [PHP 계정별 관찰과 복원 데이터 준비](examples/bookstack-reference/README.md) · [Go에서 제한 문서 열기](examples/bookstack-go/README.md) |
| 16장 성능 측정 | [벤치마크 실행](examples/ch16-benchmark/README.md) |
| 17장 서비스 전환과 복귀 | [전환 실습 실행](examples/ch17-cutover/README.md) |

`test-results/`에는 환경과 관측 결과가 있다. 외부 프로젝트의 원본과 의존성은 예제에 지정된 버전으로 빌드할 때 내려받는다. 프레임워크와 원본의 라이선스는 각 프로젝트 및 책의 부록 E에서 확인한다.
