#!/usr/bin/env bash
# TRON2TOMAN launcher.
#
#   ./run.sh            install what's missing, build the UI if it changed, start, open the browser
#   ./run.sh dev        hot-reload mode for development (backend :8000, UI :5173)
#   ./run.sh test       run backend and frontend tests
#   ./run.sh shortcut   add TRON2TOMAN to your Ubuntu app launcher
#   ./run.sh help       show this help
#
# Environment: T2T_PORT (default 8000), T2T_NO_BROWSER=1 to skip opening the browser.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$ROOT/.venv"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
PORT="${T2T_PORT:-8000}"
export T2T_PORT="$PORT"

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
info() { printf '\033[36m›\033[0m %s\n' "$*"; }
fail() { printf '\033[31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

require() {
  command -v "$1" >/dev/null 2>&1 || fail "$1 is required. Install it with: $2"
}

# Re-run a step only when its inputs changed: a stamp file stores a hash of the inputs.
inputs_hash() { cat "$@" 2>/dev/null | sha256sum | cut -d' ' -f1; }
up_to_date() { local stamp="$1"; shift; [[ -f "$stamp" && "$(cat "$stamp")" == "$(inputs_hash "$@")" ]]; }
write_stamp() { local stamp="$1"; shift; inputs_hash "$@" > "$stamp"; }

setup_backend() {
  require python3 "sudo apt install python3 python3-venv"
  if [[ ! -x "$VENV/bin/python" ]]; then
    info "Creating Python virtual environment…"
    python3 -m venv "$VENV" || fail "Could not create venv. Try: sudo apt install python3-venv"
  fi
  local stamp="$VENV/.deps-stamp"
  local reqs=("$BACKEND/requirements.txt" "$BACKEND/requirements-dev.txt")
  if ! up_to_date "$stamp" "${reqs[@]}"; then
    info "Installing Python packages…"
    "$VENV/bin/pip" install -q --upgrade pip
    "$VENV/bin/pip" install -q -r "$BACKEND/requirements-dev.txt"
    write_stamp "$stamp" "${reqs[@]}"
  fi
}

setup_frontend() {
  require npm "sudo apt install nodejs npm  (or use nvm: https://github.com/nvm-sh/nvm)"
  local stamp="$FRONTEND/node_modules/.deps-stamp"
  if ! up_to_date "$stamp" "$FRONTEND/package-lock.json"; then
    info "Installing frontend packages…"
    (cd "$FRONTEND" && npm ci --no-audit --no-fund --loglevel=error)
    write_stamp "$stamp" "$FRONTEND/package-lock.json"
  fi
}

build_frontend() {
  local stamp="$FRONTEND/dist/.build-stamp"
  local sources
  mapfile -t sources < <(find "$FRONTEND/src" "$FRONTEND/public" -type f | sort; \
    printf '%s\n' "$FRONTEND/index.html" "$FRONTEND/vite.config.ts" "$FRONTEND/package-lock.json")
  if [[ ! -f "$FRONTEND/dist/index.html" ]] || ! up_to_date "$stamp" "${sources[@]}"; then
    info "Building the interface…"
    (cd "$FRONTEND" && npm run --silent build >/dev/null)
    write_stamp "$stamp" "${sources[@]}"
  fi
}

port_busy() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }

open_browser() {
  [[ "${T2T_NO_BROWSER:-0}" == "1" ]] && return
  local url="$1"
  (
    for _ in $(seq 1 50); do
      curl -fs "$url/api/health" >/dev/null 2>&1 && break
      sleep 0.2
    done
    xdg-open "$url" >/dev/null 2>&1 || true
  ) &
}

cmd_start() {
  setup_backend
  setup_frontend
  build_frontend
  local url="http://127.0.0.1:$PORT"
  if port_busy "$PORT"; then
    if curl -fs "$url/api/health" >/dev/null 2>&1; then
      info "TRON2TOMAN is already running — opening it."
      xdg-open "$url" >/dev/null 2>&1 || echo "$url"
      return
    fi
    fail "Port $PORT is in use by another program. Try: T2T_PORT=8010 ./run.sh"
  fi
  bold "TRON2TOMAN is running at $url  (Ctrl+C to stop)"
  open_browser "$url"
  cd "$BACKEND"
  exec "$VENV/bin/uvicorn" app.main:app --host 127.0.0.1 --port "$PORT" --log-level warning
}

cmd_dev() {
  setup_backend
  setup_frontend
  bold "Dev mode: UI http://localhost:5173  ·  API http://127.0.0.1:$PORT/docs"
  trap 'kill 0' EXIT INT TERM
  (cd "$BACKEND" && "$VENV/bin/uvicorn" app.main:app --reload --host 127.0.0.1 --port "$PORT") &
  (cd "$FRONTEND" && npm run dev) &
  wait
}

cmd_test() {
  setup_backend
  setup_frontend
  bold "Backend tests"
  (cd "$BACKEND" && "$VENV/bin/pytest" -q)
  bold "Frontend type-check and tests"
  (cd "$FRONTEND" && npm run --silent typecheck && npm run --silent test)
}

cmd_shortcut() {
  local apps="$HOME/.local/share/applications"
  mkdir -p "$apps"
  cat > "$apps/tron2toman.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=TRON2TOMAN
Comment=Plan GBP → TRX → Toman transfers
Exec=bash -c '"$ROOT/run.sh"'
Icon=$FRONTEND/public/favicon.svg
Terminal=true
Categories=Finance;Office;
EOF
  chmod +x "$apps/tron2toman.desktop"
  info "Added TRON2TOMAN to your app launcher (press Super and type TRON2TOMAN)."
}

case "${1:-start}" in
  start) cmd_start ;;
  dev) cmd_dev ;;
  test) cmd_test ;;
  shortcut) cmd_shortcut ;;
  help|-h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//' ;;
  *) fail "Unknown command '$1'. Run ./run.sh help" ;;
esac
