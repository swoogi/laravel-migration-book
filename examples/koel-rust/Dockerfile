FROM python:3.14.1-alpine@sha256:b80c82b1a282283bd3e3cd3c6a4c895d56d1385879c8c82fa673e9eb4d6d4aa5 AS fixture
WORKDIR /media
COPY generate_fixture.py .
RUN python3 generate_fixture.py tone.wav

FROM rust:1.99.0-bookworm@sha256:114c7a4425406451c2866b6aafe69fe29b1b298832db1277d411ac73c82d04d6 AS build
WORKDIR /app
COPY Cargo.toml Cargo.lock player.html ./
COPY src ./src
RUN --mount=type=cache,target=/usr/local/cargo/registry,sharing=locked \
    --mount=type=cache,target=/app/target,sharing=locked \
    cargo build --locked && cp target/debug/koel-range-lab /usr/local/bin/

FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e
WORKDIR /app
COPY --from=build /usr/local/bin/koel-range-lab /usr/local/bin/
COPY --from=fixture /media/tone.wav ./storage/tone.wav
CMD ["koel-range-lab", "serve", "--host=0.0.0.0", "--port=8080"]
