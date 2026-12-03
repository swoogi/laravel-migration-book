import argparse
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


API_HEADERS = {"Accept": "application/json", "X-Api-Version": "v7"}
PLAYLIST_NAME = "Migration Lab"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def request(url, *, method="GET", headers=None, body=None):
    headers = dict(headers or {})
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    try:
        response = urlopen(Request(url, data=body, headers=headers, method=method), timeout=15)
    except HTTPError as error:
        response = error

    with response:
        return response.status, response.headers, response.read()


def api(base, path, expected, *, token=None, body=None):
    headers = dict(API_HEADERS)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    method = "GET" if body is None else "POST"
    status, response_headers, payload = request(base + path, method=method, headers=headers, body=body)
    require(status == expected, f"{method} {path}: expected {expected}, got {status}")
    require(response_headers.get_content_type() == "application/json", f"{path}: expected JSON")
    return json.loads(payload)


def prepare_playlist(base, fixture_size):
    api(base, "/api/songs", 401)
    login = api(base, "/api/me", 200, body={"email": "admin@koel.dev", "password": "KoelIsCool"})
    token = login["token"]
    initial = api(base, "/api/data", 200, token=token)
    songs = api(base, "/api/songs", 200, token=token)["data"]
    require(initial["song_count"] == 1 and len(songs) == 1, "Expected one song after scanning")
    song = songs[0]
    require(song["title"] == "tone" and song["file_size"] == fixture_size, "Unexpected song record")

    playlists = api(base, "/api/playlists", 200, token=token)
    existing = [item for item in playlists if item["name"] == PLAYLIST_NAME]
    require(len(existing) <= 1, "Multiple Migration Lab playlists found")
    playlist = existing[0] if existing else api(
        base, "/api/playlists", 201, token=token, body={"name": PLAYLIST_NAME, "songs": [song["id"]]},
    )
    items = api(base, f"/api/playlists/{playlist['id']}/songs", 200, token=token)
    require([item["id"] for item in items] == [song["id"]], "Unexpected playlist content")

    play = api(base, f"/api/songs/{song['id']}/play-url?lossless%5B%5D=wav", 200, token=token)["url"]
    signed = urlsplit(play)
    origin = urlsplit(base)
    require((signed.scheme, signed.netloc) == (origin.scheme, origin.netloc), "Unexpected play URL origin")
    require(signed.path.startswith("/play/") and signed.query, "Expected a signed media URL")
    require(request(base + signed.path)[0] == 401, "Unsigned media request was accepted")
    print("Koel PHP: login, one scanned song, playlist and signed media URL verified")
    return song["id"], playlist["id"], play


def check_audio(label, url, fixture, *, open_eof_status):
    size = len(fixture)
    last = size - 1
    unsatisfied = f"bytes */{size}"
    open_eof = (200, None, fixture) if open_eof_status == 200 else (416, unsatisfied, None)
    cases = (
        ("GET", None, 200, None, fixture),
        ("GET", "bytes=1000-1999", 206, f"bytes 1000-1999/{size}", fixture[1000:2000]),
        ("HEAD", None, 200, None, b""),
        ("GET", f"bytes={last}-", 206, f"bytes {last}-{last}/{size}", fixture[last:]),
        ("GET", f"bytes={size}-", *open_eof),
        ("GET", f"bytes={size}-{size}", 416, unsatisfied, None),
    )
    for method, byte_range, expected, content_range, body in cases:
        status, headers, payload = request(url, method=method, headers={"Range": byte_range} if byte_range else None)
        name = f"{label} {method} {byte_range or 'without Range'}"
        require(status == expected, f"{name}: expected {expected}, got {status}")
        require(headers.get("Content-Range") == content_range, f"{name}: unexpected Content-Range")
        if body is not None:
            content_length = size if method == "HEAD" else len(body)
            require(headers.get_content_type() in {"audio/wav", "audio/x-wav", "audio/wave"}, f"{name}: non-WAV type")
            require(headers.get("Content-Length") == str(content_length), f"{name}: unexpected Content-Length")
            require(payload == body, f"{name}: bytes differ from the fixture")
        print(f"{name}: HTTP {status}, {headers.get_content_type()}, "
              f"Content-Range={content_range or '-'}, body bytes={len(payload)}")


def check_snapshot(snapshot, song_id, playlist_id):
    require(snapshot.is_file(), f"Snapshot is missing: {snapshot}")
    database_uri = snapshot.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(database_uri, uri=True)) as database:
        rows = database.execute(
            """SELECT songs.id, songs.title, songs.path, playlist_song.position
               FROM playlist_song JOIN songs ON songs.id = playlist_song.song_id
               WHERE playlist_song.playlist_id = ? ORDER BY playlist_song.position""",
            (playlist_id,),
        ).fetchall()
    require(len(rows) == 1 and rows[0][:3] == (song_id, "tone", "/music/tone.wav"), "Snapshot does not match API")
    require(rows[0][3] == 1, f"Expected playlist position 1, got {rows[0][3]}")
    print(f"Snapshot: one matching song at position {rows[0][3]}")


def main():
    parser = argparse.ArgumentParser(description="Verify the Koel source and Laravel Rust transport against the same WAV.")
    php_port = os.environ.get("KOEL_PHP_PORT") or "18089"
    rust_port = os.environ.get("KOEL_RUST_PORT") or "18090"
    parser.add_argument(
        "--php", default=f"http://127.0.0.1:{php_port}",
        help="Koel PHP base URL (default: %(default)s)",
    )
    parser.add_argument(
        "--rust-play", default=f"http://127.0.0.1:{rust_port}/play",
        help="Rust media URL (default: %(default)s)",
    )
    parser.add_argument("--reference-only", action="store_true")
    parser.add_argument("--snapshot", type=Path)
    args = parser.parse_args()

    fixture = (Path(__file__).resolve().parent / ".media" / "tone.wav").read_bytes()
    song_id, playlist_id, play_url = prepare_playlist(args.php.rstrip("/"), len(fixture))
    if args.snapshot:
        check_snapshot(args.snapshot, song_id, playlist_id)
    check_audio("Koel PHP", play_url, fixture, open_eof_status=200)
    if not args.reference_only:
        check_audio("Laravel Rust", args.rust_play, fixture, open_eof_status=416)


if __name__ == "__main__":
    main()
