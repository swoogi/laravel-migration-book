# Laravel PHP에서 Go와 Rust로 · From Laravel PHP to Go and Rust

[Koel의 음원 전송 / Rust file delivery](examples/koel-rust/src/main.rs) · [BookStack의 문서 목록·검색·직접 조회 / Go document reads](examples/bookstack-go/main.go)

한국어판과 영어판이 함께 사용하는 실습 판본은 `v1.0.1`이다. 이 판본의 GitHub 릴리스 **Assets**에서 `laravel-migration-examples.zip`을 받는다. 아래 명령으로 압축을 풀고 `VERSION.txt`의 값이 책과 같은지 확인한다. [v1.0.1 다운로드](https://github.com/swoogi/laravel-migration-book/releases/tag/v1.0.1)

Both editions use the same labs. Download `laravel-migration-examples.zip` from the [v1.0.1 release](https://github.com/swoogi/laravel-migration-book/releases/tag/v1.0.1). On macOS with Colima, extract it under your home directory. On Windows, use your WSL2 Ubuntu home and terminal. Run the commands below in the directory containing the ZIP. Check that `VERSION.txt` reads `v1.0.1`.

macOS에서는 Colima에 연결된 터미널에서 사용자 홈 아래에 예제를 푼다. Windows에서는 ZIP을 WSL2 Ubuntu의 홈 아래로 옮긴 뒤 Ubuntu 터미널에서 푼다. 아래 명령은 ZIP이 있는 디렉터리에서 실행한다.

```bash
python3 -m zipfile -e laravel-migration-examples.zip .
cd laravel-migration-examples
cat VERSION.txt
docker version
docker compose version
```

## 장별 실습 실행 · Run the labs

| 실습 · Lab | 시작할 파일 · Start here |
| --- | --- |
| 4~5장 주문 API 실행과 비교 / Order lookup | [주문 조회 시작하기 / Run the order lookup](examples/ch04-first-run/README.md) |
| 6장 Koel 파일 응답 수정 / Repair a media type regression | [Rust 실습과 미디어 타입 패치 / Apply the media type patch](examples/koel-rust/README.md) |
| 8~11장 Koel 원본·Rust 비교 / Koel playback | [PHP 원본과 WAV 끝 경계 비교 / Compare end-of-file ranges with PHP](examples/koel-reference/README.md) · [Rust 전송 실습 / Serve the WAV with Rust](examples/koel-rust/README.md) |
| 12~15장 BookStack 원본·Go 비교 / BookStack reads | [계정별 조회와 복원 / Prepare PHP and restore data](examples/bookstack-reference/README.md) · [Go에서 제한 문서 열기 / Open the restricted page in Go](examples/bookstack-go/README.md) |
| 16장 성능 측정 / Benchmark | [벤치마크 실행 / Run the benchmarks](examples/ch16-benchmark/README.md) |
| 17장 서비스 전환과 복귀 / Cutover and rollback | [전환·복귀 실습 / Run the rehearsal and repeat the check](examples/ch17-cutover/README.md) |

`test-results/`에는 환경과 관측 결과가 있다. 외부 프로젝트의 원본과 의존성은 예제에 지정된 버전으로 빌드할 때 내려받는다. 프레임워크와 원본의 라이선스는 각 프로젝트 및 책의 부록 E에서 확인한다.

기본 포트가 사용 중이면 아래 명령을 실행하기 전에 `export SOURCE_PORT=28081 TARGET_PORT=28082`처럼 두 개의 빈 포트를 지정한다. 같은 터미널에서 실행하면 비교기도 그 값을 사용한다.

From the extracted directory, start the first lab with the commands below. If the default ports are busy, export two free ports in this terminal first, for example with `export SOURCE_PORT=28081 TARGET_PORT=28082`. Run the comparison while both services are healthy. It checks orders 42 and 999 against PHP and Go. Use the corresponding book chapter for each later lab. The files under `test-results/` record the runs in Korean.

```bash
cd examples/ch04-first-run
docker compose up --build --wait
cd ../..
python3 examples/ch05-compare/compare.py
```

## 장별 원본 소스 · Source index

Koel은 `v10.0.0`, BookStack은 `v26.09.3`을 기준으로 읽는다. 절의 제목을 찾아 원본 파일을 열고, 예제 코드가 같은 일을 어디에서 처리하는지 대조한다. 10장에서는 같은 입력을 처리하는 PHP와 Rust 쪽의 범위 계산을 비교한다.

The index pins Koel v10.0.0 and BookStack v26.09.3. Each entry links the user action in the chapter to the upstream code or the runnable example.

### Koel

- **8장 로그인에서 첫 화면까지 / Chapter 8. From sign-in to the first screen** [routes/web.base.php / Playback route](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/routes/web.base.php) · [resources/views/index.blade.php](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/resources/views/index.blade.php) · [resources/assets/js/services/http.ts](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/resources/assets/js/services/http.ts) · [Koel 로그인 컨트롤러 / Login controller](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Controllers/API/Auth/LoginWithCredentialsController.php)
- **8장 재생 주소를 발급하고 곡 재생을 승인하기 / Chapter 8. Issue a playback URL and authorize the song** [Koel 서명 주소 클라이언트 / Signed URL client](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/resources/assets/js/services/signedUrlService.ts) · [Koel 재생 주소 컨트롤러 / Playback URL controller](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Controllers/API/FetchSongPlayUrlController.php) · [Koel 오디오 인증 미들웨어 / Audio authentication middleware](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Middleware/AuthenticateAudioRequests.php) · [Koel 재생 컨트롤러 / Playback controller](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Controllers/PlayController.php)
- **9장 파일을 스캔하고 같은 곡 찾기 / Chapter 9. Scan a file and find the same song again** [스캔 명령 원본 / Scan command](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Console/Commands/ScanCommand.php) · [파일 분석 / File scanner](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Services/Scanners/FileScanner.php) · [곡 생성과 갱신 / Song creation and updates](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Services/SongService.php) · [경로 조회 조건 / Path lookup](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Builders/SongBuilder.php)
- **9장 재생목록의 곡과 순서 보존하기 / Chapter 9. Preserve playlist entries and their order** [재생목록 모델 / Playlist model](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Models/Playlist.php) · [재생목록 곡 조회 / Playlist song query](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Repositories/SongRepository.php) · [곡 추가와 제거 / Adding and removing tracks](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Models/Concerns/Playlists/ManagesPlayables.php)
- **10장 파일 끝에서 범위 판정이 갈리는 곳 찾기 / Chapter 10. Find where range handling diverges at EOF** [로컬 파일 응답 생성 / Local file response](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Services/Streamer/Adapters/Concerns/StreamsLocalPath.php) · [응답 클래스 / Response class](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/app/Http/Responses/StreamedFileResponse.php) · [고정 버전의 범위 처리 코드 / Range handling in the pinned Symfony version](https://github.com/symfony/http-foundation/blob/7fb73cffa06e2bcc2cb523fcccb1e8174106b206/BinaryFileResponse.php#L263-L289) · [Rust 범위 검증 구현 / Rust range validation](https://docs.rs/http-range-header/0.4.2/src/http_range_header/lib.rs.html#225-255)
- **11장 목록의 곡과 재생 요청을 연결하기 / Chapter 11. Connect a playlist entry to its playback request** [Koel의 API 라우트 / Koel API routes](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/routes/api.base.php) · [재생 라우트 / Playback route](https://github.com/koel/koel/blob/1cd9caa89911ddf6d781d5bed38111158c590b45/routes/web.base.php) · [PHP가 승인한 재생 요청에 Rust 응답을 연결하는 브라우저 검사 / Browser check that supplies Rust audio after PHP authorizes playback](examples/koel-reference/browser-check.mjs)

### BookStack

- **12장 책장·책에서 페이지의 현재 주소까지 / Chapter 12. Follow a shelf or book to the current page URL** [BookStack 웹 라우트 / BookStack web routes](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/routes/web.php) · [책의 문서 트리 / Book contents tree](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Tools/BookContents.php) · [Page 모델의 URL 생성 / Page URL generation](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Models/Page.php) · [슬러그 이력 조회 / Slug history lookup](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Tools/SlugHistory.php)
- **12장 목차·검색·직접 조회에 적용한 권한 / Chapter 12. Apply permissions to the contents, search and direct access** [콘텐츠 권한 평가 / Content permission evaluation](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Permissions/EntityPermissionEvaluator.php) · [검색 실행 / Search runner](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Search/SearchRunner.php) · [페이지 조회 / Page queries](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Queries/PageQueries.php)
- **13장 PHP 계정으로 제한 문서 조회하기 / Chapter 13. Read a restricted page under each PHP account** [원본 페이지 컨트롤러 / Source page controller](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Controllers/PageController.php) · [원본 검색 컨트롤러 / Source search controller](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Search/SearchController.php) · [관측·변환·회수 실습 / Observation, projection and revocation lab](examples/bookstack-reference/lab.py) · [Go가 읽는 문서별 역할 / Per-page roles read by Go](examples/bookstack-go/fixture.go)
- **14장 편집·저장·이력·첨부파일 따라가기 / Chapter 14. Follow an edit through saving, revisions and attachments** [편집 화면 데이터 / Editor view data](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Tools/PageEditorData.php) · [본문 저장 로직 / Page content persistence](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Tools/PageContent.php) · [수정 이력 저장소 / Revision repository](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Repos/RevisionRepo.php) · [다운로드 컨트롤러 / Attachment download controller](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Uploads/Controllers/AttachmentController.php)
- **15장 복원한 문서를 원본 API와 대조하기 / Chapter 15. Compare restored documents with the original API** [BookStack 문서 스키마 원본 / BookStack entity schema](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/database/migrations/2025_09_15_132850_create_entities_table.php) · [BookStack 페이지 API 원본 / Page API controller](https://github.com/BookStackApp/BookStack/blob/bf680915b6dbaf93eee5234ec72dc33bc5abafbf/app/Entities/Controllers/PageApiController.php) · [복원 페이지 조회 / Restored page inspection](examples/bookstack-reference/inspect_page.py) · [두 읽기 화면 비교 / Browser comparison of the two read paths](examples/bookstack-reference/browser-check.mjs)
