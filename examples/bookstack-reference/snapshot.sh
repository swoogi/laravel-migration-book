#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p .results

docker compose exec -T source-db sh -ec '
  export MYSQL_PWD="$MARIADB_ROOT_PASSWORD"
  mariadb-dump -uroot --single-transaction --no-tablespaces bookstack
' > .results/bookstack.sql

docker compose exec -T source-db sh -ec '
  export MYSQL_PWD="$MARIADB_ROOT_PASSWORD"
  mariadb -uroot -e "CREATE DATABASE IF NOT EXISTS bookstack_restore"
  mariadb -uroot bookstack_restore
' < .results/bookstack.sql

docker compose exec -T source-db sh -ec '
  export MYSQL_PWD="$MARIADB_ROOT_PASSWORD"
  mariadb -uroot --batch --raw --skip-column-names bookstack_restore
' < snapshot.sql > .results/snapshot.json

printf '%s\n' 'Restored .results/bookstack.sql to bookstack_restore and exported .results/snapshot.json'
