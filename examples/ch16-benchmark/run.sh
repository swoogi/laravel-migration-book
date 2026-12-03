#!/bin/sh
set -eu

case ${1:-} in
  koel|bookstack) workload=$1; shift ;;
  *) printf '%s\n' 'Usage: run.sh koel|bookstack [measure.py options]' >&2; exit 2 ;;
esac

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
examples=$(dirname -- "$here")
scratch=$(mktemp -d "$here/.run.XXXXXXXX")
project=$(basename "$scratch" | cut -d. -f3 | tr '[:upper:]' '[:lower:]')
project="migration-bench-$workload-$project"

source_compose() {
  docker compose -p "$project-source" -f "$scratch/$workload-reference/compose.yaml" "$@"
}

target_compose() {
  docker compose -p "$project-target" -f "$target/compose.yaml" "$@"
}

cleanup() {
  target_compose down --volumes >/dev/null 2>&1 || :
  source_compose down --volumes >/dev/null 2>&1 || :
  rm -rf -- "$scratch"
}

case "$workload" in
  koel)
    target="$examples/koel-rust"
    export KOEL_PHP_PORT=${BENCH_KOEL_PHP_PORT:-28089}
    export KOEL_RUST_PORT=${BENCH_KOEL_RUST_PORT:-28090}
    source_url="http://127.0.0.1:$KOEL_PHP_PORT"
    target_url="http://127.0.0.1:$KOEL_RUST_PORT"
    ;;
  bookstack)
    target="$examples/bookstack-go"
    export BOOKSTACK_PHP_PORT=${BENCH_BOOKSTACK_PHP_PORT:-28101}
    export BOOKSTACK_GO_PORT=${BENCH_BOOKSTACK_GO_PORT:-28102}
    export BOOKSTACK_SOURCE_URL="http://127.0.0.1:$BOOKSTACK_PHP_PORT"
    export BOOKSTACK_FIXTURE="$scratch/bookstack-reference/.results/pages.json"
    source_url=$BOOKSTACK_SOURCE_URL
    target_url="http://127.0.0.1:$BOOKSTACK_GO_PORT"
    ;;
esac
trap cleanup EXIT
trap 'exit 130' INT TERM

source="$scratch/$workload-reference"
mkdir -p "$source"
cp "$examples/$workload-reference/compose.yaml" "$source/"

if [ "$workload" = koel ]; then
  python3 -B "$target/generate_fixture.py" "$source/.media/tone.wav"
  source_compose up -d --wait --wait-timeout 150 >&2
  source_compose exec -T --user www-data koel-php \
    php artisan koel:scan --jobs=1 --no-interaction >&2
  target_compose up --build -d >&2
  until curl -fsSI "$target_url/play" >/dev/null 2>&1; do
    retries=${retries:-0}
    if [ "$retries" -ge 15 ]; then
      target_compose logs --tail 20 >&2
      exit 1
    fi
    retries=$((retries + 1))
    sleep 1
  done
else
  for file in lab.py mint-token.php snapshot.sh snapshot.sql; do
    cp "$examples/bookstack-reference/$file" "$source/"
  done
  umask 077
  mkdir -p "$source/.results"
  printf 'BOOKSTACK_APP_KEY=base64:%s\n' "$(openssl rand -base64 32)" > "$source/.env"
  source_compose up -d --wait --wait-timeout 150 >&2
  source_compose exec -T -e BOOKSTACK_FIXTURE_EMAIL=admin@admin.com \
    bookstack-php sh -c 'cd /app/www && php' \
    < "$source/mint-token.php" > "$source/.results/admin.token"
  python3 -B "$source/lab.py" seed >&2
  for role in editor reader; do
    source_compose exec -T -e "BOOKSTACK_FIXTURE_EMAIL=$role@example.test" \
      bookstack-php sh -c 'cd /app/www && php' \
      < "$source/mint-token.php" > "$source/.results/$role.token"
  done
  COMPOSE_PROJECT_NAME=$project-source sh "$source/snapshot.sh" >&2
  python3 -B "$source/lab.py" project >&2
  chmod a+r "$BOOKSTACK_FIXTURE"
  target_compose up --build -d --wait --wait-timeout 90 >&2
  python3 -B "$target/verify_access.py" --fixture "$BOOKSTACK_FIXTURE" --url "$target_url" >&2
fi

if [ "${BENCH_WAIT:-0}" = 1 ]; then
  printf '%s\n' 'Services ready. Press Enter when the Docker engine is idle.' >&2
  IFS= read -r line
fi

python3 -B "$here/measure.py" "$workload" "$source_url" "$target_url" "$source" "$@"

printf '\n%s\n' 'Post-test container snapshot (outside measured requests):' >&2
docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}' \
  $(source_compose ps -q) $(target_compose ps -q) >&2
