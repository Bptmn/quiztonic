#!/usr/bin/env bash
# QuizTonic on this machine in one command: checks uv (offers to install it), prepares .env and
# asks for the OpenRouter key when it has none, installs the dependencies, starts the server and
# opens QuizTonic in the browser, ready to use. It runs the app as a user gets it: no review
# mode, no reload on code changes; --review and --dev add them for the maintainer.
#
# .env holds the secrets only (C-new): created when missing, readable by its owner only, it gets the
# OpenRouter key typed at the prompt and nothing else; every other setting keeps its default in
# the code, or comes from quiztonic.toml when present (docs/configuration.md). The script reads
# one value from .env, OPENROUTER_API_KEY, to know whether it is set and to check it with
# OpenRouter (a free call). It never prints a secret. uv hands .env to the server (`--env-file`).
#
# An older .env, copied whole from the former .env.example, repeats the defaults and so freezes
# them. Once the dependencies are installed, `quiztonic config migrate` lists its lines that
# repeat a default or would better live in quiztonic.toml (names only, never a value) and, on
# the user's yes, removes or moves them after a backup (.env.backup-<time>, readable by its owner
# only). Python reads the defaults from config.py: this script repeats none of them.
#
# A fresh client key is generated on every run; only its SHA-256 hash is handed to the server
# started here, through the environment, so the key dies with the server. Variables already in the
# environment win over `.env`, both in uv and in pydantic-settings, so the ephemeral hash replaces
# the hashes of `.env` for this server only. The page receives the key in the address fragment
# (`/demo#key=…`), which the browser never sends to the server; the page removes it at once.
#
# --review turns on the review mode (C-49): the owner's reviews go to .reviews/ in the main
# checkout, which git and Docker ignore; QUIZTONIC_DEMO__REVIEW_DIR moves it. Without --review the
# script clears that setting for its server, so a value in .env does not turn the mode on.
# --dev reloads the server on every change to src/.
#
# Quiz memory (C-66): every quiz made here is kept in data/quiztonic.sqlite in the main checkout,
# shared by its worktrees and ignored by git and Docker, unless memory.path (environment, .env or
# quiztonic.toml, read by `quiztonic config get`) puts it elsewhere. Its scope is the whole instance (QUIZTONIC_MEMORY__SCOPE=instance,
# unless set): the client key changes at every run, and the quizzes must outlive it.
#
# Usage: ./start.sh [--port N | N] [--no-open] [--review] [--dev] [--help]   (or make demo)
# Environment: PORT (default 8000), READY_TIMEOUT (seconds, default 60), NO_COLOR,
# QUIZTONIC_DEMO__REVIEW_DIR (folder of the reviews, with --review).

set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

# ── Output ──────────────────────────────────────────────────────────────────────────────────────

is_tty=0
[[ -t 1 ]] && is_tty=1
if ((is_tty)) && [[ -z ${NO_COLOR:-} ]]; then
  use_color=1
  bold=$'\033[1m' dim=$'\033[2m' red=$'\033[31m' green=$'\033[32m' cyan=$'\033[36m'
  reset=$'\033[0m'
else
  use_color=0
  bold='' dim='' red='' green='' cyan='' reset=''
fi

section() { printf '\n%s%s%s\n' "$bold" "$1" "$reset"; }
ok() { printf '   ✅ %s\n' "$1"; }
info() { printf '   %s\n' "$1"; }
hint() { printf '   👉 %s\n' "$1"; }
warn() { printf '   ⚠️  %s\n' "$1"; }
fail() { printf '\n%s❌ %s%s\n' "$red" "$1" "$reset" >&2; }
clear_line() { if ((is_tty)); then printf '\r\033[K'; fi; }

usage() {
  cat <<'EOF'
Starts QuizTonic on this machine: asks for the OpenRouter key if .env has none, installs
the dependencies, starts the server and opens QuizTonic in the browser, ready to use.
Ctrl+C stops everything.

Usage: ./start.sh [--port N | N] [--no-open] [--review] [--dev]
       make demo [PORT=N] [ARGS="--review --dev"]

Options:
  -p, --port N   Port to listen on at 127.0.0.1 (default: $PORT, else 8000)
  --no-open      Do not open the browser
  --review       Review mode: judge each question, reviews saved on this machine only
  --dev          Reload the server on every change to src/ (development)
  -h, --help     Show this help

Variables: PORT, READY_TIMEOUT (seconds to wait for the server, default 60), NO_COLOR,
QUIZTONIC_DEMO__REVIEW_DIR (review folder with --review, default: .reviews/ in the main
checkout).
EOF
}

# ── Arguments ───────────────────────────────────────────────────────────────────────────────────

port=${PORT:-8000}
open_browser=1
review=0
dev=0
while (($#)); do
  case $1 in
    --no-open) open_browser=0 ;;
    --review) review=1 ;;
    --dev) dev=1 ;;
    -p | --port)
      if (($# < 2)); then
        fail "$1 expects a port number."
        exit 2
      fi
      port=$2
      shift
      ;;
    --port=*) port=${1#*=} ;;
    -h | --help)
      usage
      exit 0
      ;;
    '' | *[!0-9]*)
      fail "Unknown argument: $1"
      usage >&2
      exit 2
      ;;
    *) port=$1 ;;
  esac
  shift
done

number_re='^[0-9]+$'
if ! [[ $port =~ $number_re ]] || ((10#$port < 1 || 10#$port > 65535)); then
  fail "Invalid port: $port (expected an integer between 1 and 65535)."
  exit 2
fi
port=$((10#$port))
ready_timeout=${READY_TIMEOUT:-60}
if ! [[ $ready_timeout =~ $number_re ]]; then
  fail "Invalid READY_TIMEOUT: $ready_timeout (expected a number of seconds)."
  exit 2
fi
ready_timeout=$((10#$ready_timeout))

base_url="http://127.0.0.1:$port"

# The main checkout, whose .reviews/ and data/ its git worktrees share.
if common_dir=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null); then
  main_checkout=$(dirname -- "$common_dir")
else
  main_checkout=$PWD
fi

# Review mode: .reviews/ in the main checkout, unless told otherwise.
review_dir=''
if ((review)); then
  review_dir=${QUIZTONIC_DEMO__REVIEW_DIR:-"$main_checkout/.reviews"}
fi

# ── .env: one value read, one value written, nothing printed ───────────────────────────────────

# The value of a key in .env as a dotenv reader takes it: its last `KEY=value` line, `export ` and
# spaces around `=` allowed, a quoted value up to its closing quote, an unquoted one without a
# trailing ` # comment`; a Windows line end ignored.
env_value() {
  [[ -f .env ]] || return 0
  awk -v key="$1" -v single_quote="'" '
    {
      line = $0
      sub(/\r$/, "", line)
      sub(/^[ \t]*(export[ \t]+)?/, "", line)
      if (index(line, key) != 1) next
      rest = substr(line, length(key) + 1)
      if (rest !~ /^[ \t]*=/) next
      sub(/^[ \t]*=[ \t]*/, "", rest)
      quote = substr(rest, 1, 1)
      if (quote == "\"" || quote == single_quote) {
        value = substr(rest, 2)
        end = index(value, quote)
        if (end) value = substr(value, 1, end - 1)
      } else {
        value = rest
        sub(/[ \t]+#.*$/, "", value)
        sub(/[ \t]+$/, "", value)
      }
      found = 1
    }
    END { if (found) print value }
  ' .env
}

# Set a key in .env: its last line replaced, or a line added. The new file is written aside,
# readable by its owner only, then moved over the old one, so a failure halfway leaves the old one
# whole; the value goes through the environment, never on a command line.
env_temporary=''
set_env_value() {
  env_temporary=$(umask 077 && mktemp .env.XXXXXX)
  NEW_VALUE=$2 awk -v key="$1" '
    function is_the_key(line) {
      sub(/\r$/, "", line)
      sub(/^[ \t]*(export[ \t]+)?/, "", line)
      return index(line, key) == 1 && substr(line, length(key) + 1) ~ /^[ \t]*=/
    }
    NR == FNR { if (is_the_key($0)) last = FNR; next }
    FNR == last { print key "=" ENVIRON["NEW_VALUE"]; next }
    { print }
    END { if (!last) print key "=" ENVIRON["NEW_VALUE"] }
  ' .env .env >"$env_temporary"
  mv -f -- "$env_temporary" .env
  env_temporary=''
}

# The OpenRouter key the server will use: from the environment first (it wins over .env), else
# from .env.
openrouter_key() {
  if [[ -n ${OPENROUTER_API_KEY:-} ]]; then printf '%s\n' "$OPENROUTER_API_KEY"; else env_value OPENROUTER_API_KEY; fi
}

# Whether OpenRouter takes the key: `valid`, `refused` (401: revoked or mistyped) or `unknown`
# (no network, OpenRouter down, a proxy in the way). Reading the key's own details costs no
# credit. The key reaches curl on its input, never on its command line.
openrouter_key_check() {
  local status
  status=$(openrouter_key | awk '{ printf "header = \"Authorization: Bearer %s\"\n", $0 }' |
    curl -q --proto '=https' --silent --output /dev/null --write-out '%{http_code}' \
      --max-time 10 --config - https://openrouter.ai/api/v1/key 2>/dev/null) || status=''
  case $status in
    200) echo valid ;;
    401) echo refused ;;
    *) echo unknown ;;
  esac
}

# The key typed at the terminal into `typed_key`, echo off before the question shows.
# shellcheck disable=SC2329 # run by the signal trap
restore_terminal() { [[ ! -t 0 ]] || stty echo 2>/dev/null || true; }
read_openrouter_key() {
  stty -echo 2>/dev/null || true
  printf '\n   %s👉 Paste your OpenRouter key, then press Enter (it stays hidden):%s ' "$bold" "$reset"
  IFS= read -r typed_key || typed_key=''
  restore_terminal
  printf '\n'
  typed_key=${typed_key//[[:space:]]/}
}

# ── Cleanup: stop the whole server process group, whatever ends the script ────────────────────

server_pid=''
tail_pid=''
log_dir=''
cleaned_up=0

port_owners() {
  # Listeners on the port as "command (PID n)", from lsof's machine-readable output.
  command -v lsof >/dev/null 2>&1 || return 0
  local pid='' line
  while IFS= read -r line; do
    case $line in
      p*) pid=${line#p} ;;
      c*) printf '%s (PID %s)\n' "${line#c}" "$pid" ;;
    esac
  done < <(lsof -nP -iTCP:"$port" -sTCP:LISTEN -Fpc 2>/dev/null || true) | sort -u
}

port_in_use() {
  [[ -n $(port_owners) ]] && return 0
  (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null
}

# shellcheck disable=SC2329 # called from cleanup, which a trap runs
group_alive() { kill -0 -- "-$server_pid" 2>/dev/null; }

# shellcheck disable=SC2329 # called from cleanup, which a trap runs
stop_server() {
  # `uv run` starts uvicorn (with --dev, a reload supervisor and a worker): all of them share the
  # process group created for the server (set -m below), so one signal reaches them all.
  info "Stopping QuizTonic…"
  kill -TERM -- "-$server_pid" 2>/dev/null || kill -TERM "$server_pid" 2>/dev/null
  local i
  for ((i = 0; i < 50; i++)); do
    group_alive || break
    sleep 0.2
  done
  if group_alive; then
    warn "Too slow to stop: processes killed (SIGKILL)."
    kill -KILL -- "-$server_pid" 2>/dev/null
  fi
  { wait "$server_pid"; } 2>/dev/null
  ok "QuizTonic stopped."
  for ((i = 0; i < 25; i++)); do
    port_in_use || break
    sleep 0.2
  done
  if port_in_use; then
    warn "Port $port is still in use: $(port_owners | paste -sd ' ' -)"
  else
    ok "Port $port freed."
  fi
}

# shellcheck disable=SC2329 # run by the EXIT trap
cleanup() {
  ((cleaned_up)) && return 0
  cleaned_up=1
  set +e
  if [[ -n $tail_pid ]]; then
    kill "$tail_pid" 2>/dev/null
    { wait "$tail_pid"; } 2>/dev/null
  fi
  if [[ -n $server_pid ]] && group_alive; then
    stop_server
  fi
  if [[ -n $log_dir ]]; then
    rm -rf -- "$log_dir"
  fi
  if [[ -n $env_temporary ]]; then
    rm -f -- "$env_temporary"
  fi
  restore_terminal
}

# shellcheck disable=SC2329 # run by the INT, TERM and HUP trap
on_signal() {
  trap '' INT TERM HUP # an impatient second Ctrl+C must not cut the cleanup short
  clear_line
  section "🛑 Stop requested"
  cleanup
  printf '\n👋 See you soon on QuizTonic!\n'
  exit 0
}

trap on_signal INT TERM HUP
trap cleanup EXIT

# ── 1. Checks ───────────────────────────────────────────────────────────────────────────────────

printf '\n%s🧠 QuizTonic · turn a document into a checked quiz%s\n' "$bold" "$reset"

section "🔎 Checks"
if ! command -v curl >/dev/null 2>&1; then
  fail "curl not found: install it with your system's package manager, then run ./start.sh again."
  exit 1
fi
# uv installs Python and every dependency of the project; its own installer puts it in ~/.local/bin.
uv_install='curl -LsSf https://astral.sh/uv/install.sh | sh'
if ! command -v uv >/dev/null 2>&1 && [[ -x ${HOME:-}/.local/bin/uv ]]; then
  PATH="$HOME/.local/bin:$PATH"
fi
if ! command -v uv >/dev/null 2>&1; then
  if [[ ! -t 0 ]]; then
    fail "uv not found: it installs Python and the project's dependencies."
    hint "Install it ($uv_install), then run ./start.sh again." >&2
    exit 1
  fi
  info "uv is missing: it installs Python and the project's dependencies, in your user folder."
  printf '   %s👉 Install it now with its official installer? [Y/n]%s ' "$bold" "$reset"
  IFS= read -r answer || answer=n
  case $answer in
    '' | [Yy]*) ;;
    *)
      fail "Stopped: uv is needed."
      hint "Install it yourself ($uv_install), then run ./start.sh again." >&2
      exit 1
      ;;
  esac
  if ! sh -c "$uv_install" >/dev/null 2>&1; then
    fail "The installation of uv failed."
    hint "Run it yourself to see why: $uv_install" >&2
    exit 1
  fi
  PATH="$HOME/.local/bin:$PATH"
  command -v uv >/dev/null 2>&1 || { fail "uv was installed, but cannot be found: open a new terminal and run ./start.sh again."; exit 1; }
fi
ok "uv $(uv --version | cut -d ' ' -f 2)"

# ── 1b. .env and the OpenRouter key ─────────────────────────────────────────────────────────────

if [[ ! -f .env ]]; then
  (umask 077 && printf '%s\n' \
    "# QuizTonic's secrets, readable by you only and never committed. Other settings:" \
    '# quiztonic.toml (optional), see docs/configuration.md.' >.env)
  ok ".env created (readable by you only, never committed)"
fi
if [[ -z $(openrouter_key) ]]; then
  section "🔐 Your OpenRouter key"
  info "QuizTonic calls its AI models through OpenRouter. Create a key on"
  info "https://openrouter.ai/keys, on an account with a little credit (a quiz costs a few cents at most)."
  info "Tip: give the key a spending limit."
  if [[ ! -t 0 ]]; then
    fail "No OpenRouter key: set OPENROUTER_API_KEY in $PWD/.env, then run ./start.sh again."
    exit 1
  fi
  typed_key=''
  while [[ -z $typed_key ]]; do
    read_openrouter_key
    [[ -n $typed_key ]] || info "Nothing was pasted. Paste the key (it starts with sk-or-), or press Ctrl+C to stop."
  done
  set_env_value OPENROUTER_API_KEY "$typed_key"
  ok "Key saved in .env (readable by you only, never committed)"
fi
key_check=$(openrouter_key_check)
if [[ $key_check == refused && -t 0 && -z ${OPENROUTER_API_KEY:-} ]]; then
  section "🔐 OpenRouter refuses your key"
  info "The key in .env was revoked or mistyped. Paste a new one (https://openrouter.ai/keys),"
  info "or press Enter to keep the one in .env."
  while [[ $key_check == refused ]]; do
    read_openrouter_key
    [[ -n $typed_key ]] || break
    set_env_value OPENROUTER_API_KEY "$typed_key"
    key_check=$(openrouter_key_check)
    [[ $key_check != refused ]] || info "OpenRouter refuses this one too: paste another, or press Enter."
  done
fi
case $key_check in
  valid) ok "OpenRouter accepts the key" ;;
  refused) warn "OpenRouter refuses the key: the server starts, but every quiz will fail until you replace it in .env." ;;
  *) info "The key could not be checked with OpenRouter now: the first quiz will tell." ;;
esac
if port_in_use; then
  fail "Port $port is already in use."
  owners=$(port_owners)
  containers=''
  if command -v docker >/dev/null 2>&1; then
    # Name and compose working directory of each container publishing the port.
    containers=$(docker ps --filter "publish=$port" \
      --format '{{.Names}}|{{.Label "com.docker.compose.project.working_dir"}}' 2>/dev/null ||
      true)
  fi
  other_port="./start.sh --port $((port + 1))  (or make demo PORT=$((port + 1)))"
  {
    if [[ -n $containers ]]; then
      names=$(cut -d '|' -f 1 <<<"$containers" | paste -sd ' ' -)
      info "Used by the Docker container: $names"
      if cut -d '|' -f 2 <<<"$containers" | grep -qxF "$PWD"; then
        hint "Stop it: docker compose down"
      else
        hint "Stop it: docker stop $names"
      fi
      hint "Or start the demo on another port: $other_port"
    elif [[ -n $owners ]]; then
      info "Used by: $(paste -sd ' ' - <<<"$owners")"
      hint "Stop it: kill $(lsof -t -iTCP:"$port" -sTCP:LISTEN 2>/dev/null | sort -u | paste -sd ' ' -)"
      hint "Or start the demo on another port: $other_port"
    else
      hint "Start the demo on another port: $other_port"
    fi
  } >&2
  exit 1
fi
ok "Port $port free"

# ── 1c. Dependencies ────────────────────────────────────────────────────────────────────────────

section "📦 Installing QuizTonic (a minute the first time, then instant)"
tmp_root=${TMPDIR:-/tmp}
log_dir=$(mktemp -d "${tmp_root%/}/quiztonic-demo.XXXXXX")
began=$SECONDS
uv sync --locked >"$log_dir/install.log" 2>&1 &
install_pid=$!
frames=('⠋' '⠙' '⠹' '⠸' '⠼' '⠴' '⠦' '⠧' '⠇' '⠏')
tick=0
if ((is_tty)); then
  while kill -0 "$install_pid" 2>/dev/null; do
    printf '\r   %s%s%s Python and the dependencies… %s%2d s%s' \
      "$cyan" "${frames[tick % 10]}" "$reset" "$dim" "$((SECONDS - began))" "$reset"
    tick=$((tick + 1))
    sleep 0.2
  done
fi
if ! wait "$install_pid"; then
  clear_line
  fail "The installation failed."
  {
    printf '\n   %sLast lines of uv'"'"'s output:%s\n' "$dim" "$reset"
    tail -n 20 "$log_dir/install.log" | sed 's/^/   │ /'
  } >&2
  exit 1
fi
clear_line
ok "Installed ($((SECONDS - began)) s)"

# ── 1d. An older .env that repeats the defaults ────────────────────────────────────────────────

# `check` exits with 3 when .env has lines to tidy. `migrate` shows them (names only) and asks.
config_status=0
config_report=$(uv run --quiet quiztonic config check 2>&1) || config_status=$?
if ((config_status == 3)); then
  section "🧹 Tidying your .env"
  info "Your .env repeats settings that now have defaults in the code: a value there would"
  info "hide a better default in a future version."
  if [[ -t 0 ]]; then
    uv run --quiet quiztonic config migrate --indent '   ' || warn "Left as it is."
  else
    while IFS= read -r line; do info "$line"; done <<<"$config_report"
  fi
elif ((config_status != 0)); then
  warn "The configuration could not be checked:"
  while IFS= read -r line; do printf '   │ %s\n' "$line"; done <<<"$config_report" >&2
fi

# ── 2. Ephemeral key ────────────────────────────────────────────────────────────────────────────

section "🔒 Securing this session"
if ! key_lines=$(uv run --quiet quiztonic hash-key --plain); then
  fail "Key generation failed (uv run quiztonic hash-key --plain)."
  exit 1
fi
api_key=${key_lines%%$'\n'*}
key_hash=${key_lines#*$'\n'}
hash_re='^[0-9a-f]{64}$'
if [[ $api_key != qt_* ]] || ! [[ $key_hash =~ $hash_re ]]; then
  fail "Unexpected output from quiztonic hash-key --plain."
  exit 1
fi
ok "Private access key created for this session"

# ── 3. Server ───────────────────────────────────────────────────────────────────────────────────

section "🚀 Starting the server"
log_file="$log_dir/server.log"
if ((use_color)); then
  uvicorn_colors=--use-colors server_no_color=''
else
  uvicorn_colors=--no-use-colors server_no_color=1
fi
reload_args=()
if ((dev)); then
  reload_args=(--reload --reload-dir src)
  info "Development mode: reloaded on every change to src/"
fi
if [[ -n $review_dir ]]; then
  info "Review mode: reviews saved in $review_dir"
fi

# Quiz memory: data/ of the main checkout and the whole instance as scope, unless set in the
# environment, .env or quiztonic.toml (one line per name, empty when left at the default).
memory_path='' memory_scope='' memory_enabled=''
if memory_lines=$(uv run --quiet quiztonic config get memory.path memory.scope memory.enabled); then
  { IFS= read -r memory_path; IFS= read -r memory_scope; IFS= read -r memory_enabled; } <<<"$memory_lines" || true
fi
memory_path=${memory_path:-"$main_checkout/data/quiztonic.sqlite"}
memory_scope=${memory_scope:-instance}

# Job control gives the server its own process group: Ctrl+C reaches only this script, whose
# trap then stops the whole group (uv, the reload supervisor and the worker with --dev) and
# frees the port.
set -m
QUIZTONIC_API_KEY_HASHES="$key_hash" \
  QUIZTONIC_DEMO_ENABLED=true \
  QUIZTONIC_DEMO__REVIEW_DIR="$review_dir" \
  QUIZTONIC_MEMORY__PATH="$memory_path" \
  QUIZTONIC_MEMORY__SCOPE="$memory_scope" \
  QUIZTONIC_LOG_FORMAT="${QUIZTONIC_LOG_FORMAT:-console}" \
  NO_COLOR="$server_no_color" \
  PYTHONUNBUFFERED=1 \
  uv run --env-file .env uvicorn quiztonic.api.app:create_app --factory \
  --host 127.0.0.1 --port "$port" ${reload_args[@]+"${reload_args[@]}"} --no-access-log "$uvicorn_colors" \
  </dev/null >"$log_file" 2>&1 &
server_pid=$!
set +m

startup_failed() {
  clear_line
  fail "$1"
  {
    printf '\n   %sLast lines of the server log:%s\n' "$dim" "$reset"
    tail -n 30 "$log_file" | sed 's/^/   │ /'
  } >&2
  exit 1
}

# ── 4. Readiness ────────────────────────────────────────────────────────────────────────────────

((is_tty)) || info "⏳ Waiting for /v1/ready (${ready_timeout} s at most)…"
started=$SECONDS
tick=0
while :; do
  if ! kill -0 "$server_pid" 2>/dev/null; then
    startup_failed "The server stopped during startup."
  fi
  # With --dev (reload), the supervisor outlives a worker that crashed while loading the app (bad
  # setting, broken import): a Python traceback before readiness fails fast instead of waiting
  # for the timeout.
  if grep -q '^Traceback (most recent call last):' "$log_file"; then
    sleep 0.5 # let the rest of the traceback reach the log
    startup_failed "The server crashed at startup."
  fi
  status=$(curl -s -o "$log_dir/ready.json" -w '%{http_code}' --max-time 1 "$base_url/v1/ready" ||
    true)
  [[ $status == 200 ]] && break
  if [[ $status == 503 ]]; then
    # The catalog check runs before the server accepts requests: a 503 will not fix itself.
    startup_failed "The server responds, but the OpenRouter catalog check fails: $(cat "$log_dir/ready.json")"
  fi
  elapsed=$((SECONDS - started))
  if ((elapsed >= ready_timeout)); then
    startup_failed "The server is not ready after ${ready_timeout} s (READY_TIMEOUT)."
  fi
  if ((is_tty)); then
    printf '\r   %s%s%s Waiting for /v1/ready… %s%2d s%s' \
      "$cyan" "${frames[tick % 10]}" "$reset" "$dim" "$elapsed" "$reset"
  fi
  tick=$((tick + 1))
  sleep 0.2
done
clear_line
ok "Server ready in $((SECONDS - started)) s (/v1/ready)"

# Free check that the server accepts the ephemeral key: an empty quiz request is refused by
# validation (422) after authentication, before any model call; a 401 means the hash was ignored.
auth_status=$(printf 'Authorization: Bearer %s\n' "$api_key" |
  curl -s -o /dev/null -w '%{http_code}' --max-time 5 -X POST "$base_url/v1/quizzes" \
    -H @- -H 'Content-Type: application/json' -d '{}' || true)
if [[ $auth_status != 422 ]]; then
  startup_failed "The server refuses the ephemeral key (HTTP $auth_status instead of 422)."
fi
ok "Access checked (free, no model call)"
# The live logs start after the startup lines and the access line of this check; counting lines
# (not following from the end) keeps every request made from here on.
sleep 0.3
logs_from=$(($(wc -l <"$log_file") + 1))

# ── 5. Banner ───────────────────────────────────────────────────────────────────────────────────

# The page reads the key from the fragment, which the browser keeps to itself, and removes it.
page_url="$base_url/demo#key=$api_key"
opened=0
if ((open_browser)) && [[ -z ${SSH_CONNECTION:-}${SSH_TTY:-} ]]; then
  if [[ $(uname -s) == Darwin ]] && command -v open >/dev/null 2>&1; then
    open "$page_url" >/dev/null 2>&1 && opened=1
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$page_url" >/dev/null 2>&1 && opened=1
  fi
fi

rule='════════════════════════════════════════════════════════════════════'
printf '\n%s%s%s\n\n' "$green" "$rule" "$reset"
printf '   %s🎉 QuizTonic is ready!%s\n\n' "$bold" "$reset"
if ((opened)); then
  printf '   🌐 Opened in your browser: %s%s/demo%s\n' "$cyan" "$base_url" "$reset"
else
  printf '   🌐 Open this address in your browser:\n      %s%s%s\n' "$cyan" "$page_url" "$reset"
fi
if [[ -n $review_dir ]]; then
  printf '   📝 Review mode    reviews saved in %s (on this machine only)\n' "$review_dir"
fi
case $memory_enabled in
  [Ff][Aa][Ll][Ss][Ee] | 0 | [Nn][Oo] | [Oo][Ff][Ff]) ;;
  *) printf '   🗂️  My quizzes     kept in %s (on this machine only)\n' "$memory_path" ;;
esac
if ((dev)); then
  printf '   🛠️  Development    reloaded on every change to src/; API reference at %s/docs\n' "$base_url"
fi
printf '\n   💸 Each quiz uses a little OpenRouter credit (a few cents at most).\n'
printf '   🛑 To stop: %sCtrl+C%s in this terminal\n' "$bold" "$reset"
printf '\n%s%s%s\n' "$green" "$rule" "$reset"

# ── 7. Live logs until Ctrl+C ───────────────────────────────────────────────────────────────────

section "📜 Activity"
printf '   %s(live; Ctrl+C to stop)%s\n\n' "$dim" "$reset"
tail -n "+$logs_from" -f "$log_file" &
tail_pid=$!

server_status=0
{ wait "$server_pid"; } 2>/dev/null || server_status=$?
fail "The server stopped by itself (code $server_status)."
exit 1
