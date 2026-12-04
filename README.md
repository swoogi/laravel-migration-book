# Laravel PHP에서 Go와 Rust로 실습 예제

[Koel의 음원 파일을 전송하는 Rust 코드](examples/koel-rust/src/main.rs) · [BookStack의 문서 목록·검색·직접 조회를 처리하는 Go 코드](examples/bookstack-go/main.go)

이 책의 예제 판본은 `KO-1.0.0`이다. GitHub 릴리스의 **Assets**에서 `laravel-migration-examples-ko.zip`을 받는다. 아래 명령으로 압축을 풀고 `VERSION.txt`의 값이 책과 같은지 확인한다. [판본별 다운로드](https://github.com/swoogi/laravel-migration-book/releases/tag/KO-1.0.0)

macOS에서는 Colima에 연결된 터미널에서 사용자 홈 아래에 예제를 푼다. Windows에서는 ZIP을 WSL2 Ubuntu의 홈 아래로 옮긴 뒤 Ubuntu 터미널에서 푼다. 아래 명령은 ZIP이 있는 디렉터리에서 실행한다.

```bash
python3 -m zipfile -e laravel-migration-examples-ko.zip .
cd laravel-migration-examples-ko
cat VERSION.txt
docker version
docker compose version
```

## 장별 실습 실행

| 실습 | 시작할 파일 |
| --- | --- |
| 4~5장 주문 API 실행과 비교 | [주문 조회 시작하기](examples/ch04-first-run/README.md) |
| 6장 Koel 파일 응답 수정 | [Rust 실습과 미디어 타입 패치](examples/koel-rust/README.md) |
| 8~11장 Koel 원본·Rust 비교 | [PHP 원본 실행과 같은 WAV의 끝 경계 비교](examples/koel-reference/README.md) · [Rust 전송 실습](examples/koel-rust/README.md) |
| 12~15장 BookStack 원본·Go 비교 | [PHP 계정별 관찰과 복원 데이터 준비](examples/bookstack-reference/README.md) · [Go에서 제한 문서 열기](examples/bookstack-go/README.md) |
| 16장 성능 측정 | [벤치마크 실행](examples/ch16-benchmark/README.md) |
| 17장 서비스 전환과 복귀 | [전환 실습 실행](examples/ch17-cutover/README.md) |

`test-results/`에는 환경과 관측 결과가 있다. 외부 프로젝트의 원본과 의존성은 예제에 지정된 버전으로 빌드할 때 내려받는다. 프레임워크와 원본의 라이선스는 각 프로젝트 및 책의 부록 E에서 확인한다.

## 장별 원본 소스

Koel은 `v10.0.0`, BookStack은 `v26.09.3`을 기준으로 읽는다. 절의 제목을 찾아 원본 파일을 열고, 예제 코드가 같은 일을 어디에서 처리하는지 대조한다. 10장에서는 같은 입력을 처리하는 PHP와 Rust 쪽의 범위 계산을 비교한다.

### Koel

- **8장 로그인에서 첫 화면까지** [routes/web.base.php](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/routes/web.base.php) · [resources/views/index.blade.php](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/resources/views/index.blade.php) · [resources/assets/js/services/http.ts](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/resources/assets/js/services/http.ts) · [Koel 로그인 컨트롤러](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Controllers/API/Auth/LoginWithCredentialsController.php)
- **8장 재생 주소를 발급하고 곡 재생을 승인하기** [Koel 서명 주소 클라이언트](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/resources/assets/js/services/signedUrlService.ts) · [Koel 재생 주소 컨트롤러](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Controllers/API/FetchSongPlayUrlController.php) · [Koel 오디오 인증 미들웨어](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Middleware/AuthenticateAudioRequests.php) · [Koel 재생 컨트롤러](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Controllers/PlayController.php)
- **9장 파일을 스캔하고 같은 곡 찾기** [스캔 명령 원본](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Console/Commands/ScanCommand.php) · [파일 분석](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Services/Scanners/FileScanner.php) · [곡 생성과 갱신](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Services/SongService.php) · [경로 조회 조건](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Builders/SongBuilder.php)
- **9장 재생목록의 곡과 순서 보존하기** [재생목록 모델](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Models/Playlist.php) · [재생목록 곡 조회](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Repositories/SongRepository.php) · [곡 추가와 제거](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Models/Concerns/Playlists/ManagesPlayables.php)
- **10장 파일 끝에서 범위 판정이 갈리는 곳 찾기** [로컬 파일 응답 생성](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Services/Streamer/Adapters/Concerns/StreamsLocalPath.php) · [응답 클래스](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Responses/StreamedFileResponse.php) · [고정 버전의 범위 처리 코드](https://github.com/symfony/http-foundation/blob/7fb73cffa06e2bcc2cb523fcccb1e8174106b206/BinaryFileResponse.php#L263-L289) · [Rust 범위 검증 구현](https://docs.rs/http-range-header/0.4.2/src/http_range_header/lib.rs.html#225-255)
- **11장 목록의 곡과 재생 요청을 연결하기** [Koel의 API 라우트](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/routes/api.base.php) · [재생 라우트](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/routes/web.base.php) · [PHP가 승인한 재생 요청에 Rust 응답을 연결하는 브라우저 검사](examples/koel-reference/browser-check.mjs)

### BookStack

- **12장 책장·책에서 페이지의 현재 주소까지** [BookStack 웹 라우트](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/routes/web.php) · [책의 문서 트리](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Tools/BookContents.php) · [Page 모델의 URL 생성](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Models/Page.php) · [슬러그 이력 조회](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Tools/SlugHistory.php)
- **12장 목차·검색·직접 조회에 적용한 권한** [콘텐츠 권한 평가](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Permissions/EntityPermissionEvaluator.php) · [검색 실행](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Search/SearchRunner.php) · [페이지 조회](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Queries/PageQueries.php)
- **13장 PHP 계정으로 제한 문서 조회하기** [원본 페이지 컨트롤러](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Controllers/PageController.php) · [원본 검색 컨트롤러](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Search/SearchController.php) · [관측·변환·회수 실습](examples/bookstack-reference/lab.py) · [Go가 읽는 문서별 역할](examples/bookstack-go/fixture.go)
- **14장 편집·저장·이력·첨부파일 따라가기** [편집 화면 데이터](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Tools/PageEditorData.php) · [본문 저장 로직](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Tools/PageContent.php) · [수정 이력 저장소](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Repos/RevisionRepo.php) · [다운로드 컨트롤러](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Uploads/Controllers/AttachmentController.php)
- **15장 복원한 문서를 원본 API와 대조하기** [BookStack 문서 스키마 원본](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/database/migrations/2025_09_15_132850_create_entities_table.php) · [BookStack 페이지 API 원본](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Controllers/PageApiController.php) · [복원 페이지 조회](examples/bookstack-reference/inspect_page.py) · [두 읽기 화면 비교](examples/bookstack-reference/browser-check.mjs)
