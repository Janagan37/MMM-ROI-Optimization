#!/usr/bin/env bash
# Private PostgreSQL cluster inside the project (unix socket only, no TCP, no sudo).
# Usage: scripts/db.sh start|stop|status|psql
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BIN="${PG_BIN:-/usr/lib/postgresql/18/bin}"
DATA="$ROOT/.pgdata"; SOCK="$ROOT/.pgrun"; PORT=5433
mkdir -p "$SOCK"; chmod 700 "$SOCK"
case "${1:-start}" in
  start)
    [ -f "$DATA/PG_VERSION" ] || "$BIN/initdb" -D "$DATA" -U mmm --auth=trust --encoding=UTF8 >/dev/null
    "$BIN/pg_ctl" -D "$DATA" status >/dev/null 2>&1 ||
      "$BIN/pg_ctl" -D "$DATA" -l "$ROOT/.pgdata/server.log" -o "-p $PORT -k '$SOCK' -c listen_addresses=''" -w start >/dev/null
    psql -h "$SOCK" -p $PORT -U mmm -d postgres -Atc "select 1 from pg_database where datname='mmm'" | grep -q 1 ||
      psql -h "$SOCK" -p $PORT -U mmm -d postgres -qc "create database mmm"
    echo "PostgreSQL ready (socket $SOCK, port $PORT, db mmm)";;
  stop) "$BIN/pg_ctl" -D "$DATA" -w stop;;
  status) "$BIN/pg_ctl" -D "$DATA" status;;
  psql) exec psql -h "$SOCK" -p $PORT -U mmm -d mmm;;
esac
