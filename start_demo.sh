#!/usr/bin/env bash
# Launch the local QuizTonic demo in one command.
#
# A fresh client key is generated on every run; only its SHA-256 hash is handed to the server
# started here, through the environment, so the key dies with the server. `.env` is never read,
# printed or modified by this script: only its presence is checked, and uv hands it to the server
# (`--env-file`) for OPENROUTER_API_KEY and the LANGSMITH_* variables. Variables already in the
# environment win over `.env`, both in uv and in pydantic-settings, so the ephemeral hash replaces
# the hashes of `.env` for this server only.
#
# The review mode is on (DESIGN C-new): the owner's reviews go to .reviews/ in the main checkout,
# which git and Docker ignore; --no-review turns it off, QUIZTONIC_DEMO__REVIEW_DIR moves it.
#
# Usage: ./start_demo.sh [--port N | N] [--no-open] [--no-review] [--help]
# Environment: PORT (default 8000), READY_TIMEOUT (seconds, default 60), NO_COLOR,
# QUIZTONIC_DEMO__REVIEW_DIR (folder of the reviews).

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
Lance la démo locale de QuizTonic : clé client éphémère, serveur uvicorn (rechargement
automatique), page /demo ouverte dans le navigateur, journaux en direct. Ctrl+C arrête tout.

Usage : ./start_demo.sh [--port N | N] [--no-open] [--no-review]
        make demo [PORT=N] [ARGS=--no-open]

Options :
  -p, --port N   Port d'écoute sur 127.0.0.1 (défaut : $PORT, sinon 8000)
  --no-open      Ne pas ouvrir le navigateur
  --no-review    Sans le mode relecture (jugements des quiz enregistrés sur cette machine)
  -h, --help     Afficher cette aide

Variables : PORT, READY_TIMEOUT (secondes d'attente du serveur, défaut 60), NO_COLOR,
QUIZTONIC_DEMO__REVIEW_DIR (dossier des relectures, défaut : .reviews/ du dépôt principal).
EOF
}

# ── Arguments ───────────────────────────────────────────────────────────────────────────────────

port=${PORT:-8000}
open_browser=1
review=1
while (($#)); do
  case $1 in
    --no-open) open_browser=0 ;;
    --no-review) review=0 ;;
    -p | --port)
      if (($# < 2)); then
        fail "$1 attend un numéro de port."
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
      fail "Argument inconnu : $1"
      usage >&2
      exit 2
      ;;
    *) port=$1 ;;
  esac
  shift
done

number_re='^[0-9]+$'
if ! [[ $port =~ $number_re ]] || ((10#$port < 1 || 10#$port > 65535)); then
  fail "Port invalide : $port (attendu : un entier entre 1 et 65535)."
  exit 2
fi
port=$((10#$port))
ready_timeout=${READY_TIMEOUT:-60}
if ! [[ $ready_timeout =~ $number_re ]]; then
  fail "READY_TIMEOUT invalide : $ready_timeout (attendu : un nombre de secondes)."
  exit 2
fi
ready_timeout=$((10#$ready_timeout))

base_url="http://127.0.0.1:$port"

# Review mode: .reviews/ in the main checkout, shared by its git worktrees, unless told otherwise.
review_dir=''
if ((review)); then
  if [[ -n ${QUIZTONIC_DEMO__REVIEW_DIR:-} ]]; then
    review_dir=$QUIZTONIC_DEMO__REVIEW_DIR
  elif common_dir=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null); then
    review_dir="$(dirname -- "$common_dir")/.reviews"
  else
    review_dir="$PWD/.reviews"
  fi
fi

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
  # uvicorn --reload runs a supervisor and a worker under `uv run`: all of them share the
  # process group created for the server (set -m below), so one signal reaches them all.
  info "Arrêt de uvicorn et de ses processus…"
  kill -TERM -- "-$server_pid" 2>/dev/null || kill -TERM "$server_pid" 2>/dev/null
  local i
  for ((i = 0; i < 50; i++)); do
    group_alive || break
    sleep 0.2
  done
  if group_alive; then
    warn "Arrêt trop lent : processus tués (SIGKILL)."
    kill -KILL -- "-$server_pid" 2>/dev/null
  fi
  { wait "$server_pid"; } 2>/dev/null
  ok "Serveur arrêté, clé éphémère révoquée."
  for ((i = 0; i < 25; i++)); do
    port_in_use || break
    sleep 0.2
  done
  if port_in_use; then
    warn "Le port $port est encore occupé : $(port_owners | paste -sd ' ' -)"
  else
    ok "Port $port libéré."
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
}

# shellcheck disable=SC2329 # run by the INT, TERM and HUP trap
on_signal() {
  trap '' INT TERM HUP # an impatient second Ctrl+C must not cut the cleanup short
  clear_line
  section "🛑 Arrêt demandé"
  cleanup
  printf '\n👋 À bientôt sur QuizTonic !\n'
  exit 0
}

trap on_signal INT TERM HUP
trap cleanup EXIT

# ── 1. Checks ───────────────────────────────────────────────────────────────────────────────────

printf '\n%s🧠 QuizTonic · démo locale%s\n' "$bold" "$reset"

section "🔎 Vérifications"
if ! command -v uv >/dev/null 2>&1; then
  fail "uv est introuvable."
  hint "Installez-le : https://docs.astral.sh/uv/getting-started/installation/" >&2
  exit 1
fi
ok "uv $(uv --version | cut -d ' ' -f 2)"
if ! command -v curl >/dev/null 2>&1; then
  fail "curl est introuvable : il sert à attendre que le serveur soit prêt."
  exit 1
fi
if [[ ! -f .env ]]; then
  fail "Le fichier .env est introuvable."
  hint "Copiez .env.example vers .env, puis renseignez au moins OPENROUTER_API_KEY." >&2
  exit 1
fi
ok ".env présent (son contenu n'est pas lu par ce script)"
if port_in_use; then
  fail "Le port $port est déjà occupé."
  owners=$(port_owners)
  containers=''
  if command -v docker >/dev/null 2>&1; then
    # Name and compose working directory of each container publishing the port.
    containers=$(docker ps --filter "publish=$port" \
      --format '{{.Names}}|{{.Label "com.docker.compose.project.working_dir"}}' 2>/dev/null ||
      true)
  fi
  other_port="./start_demo.sh --port $((port + 1))  (ou make demo PORT=$((port + 1)))"
  {
    if [[ -n $containers ]]; then
      names=$(cut -d '|' -f 1 <<<"$containers" | paste -sd ' ' -)
      info "Occupé par le conteneur Docker : $names"
      if cut -d '|' -f 2 <<<"$containers" | grep -qxF "$PWD"; then
        hint "Arrêtez-le : docker compose down"
      else
        hint "Arrêtez-le : docker stop $names"
      fi
      hint "Ou lancez la démo sur un autre port : $other_port"
    elif [[ -n $owners ]]; then
      info "Occupé par : $(paste -sd ' ' - <<<"$owners")"
      hint "Arrêtez-le : kill $(lsof -t -iTCP:"$port" -sTCP:LISTEN 2>/dev/null | sort -u | paste -sd ' ' -)"
      hint "Ou lancez la démo sur un autre port : $other_port"
    else
      hint "Lancez la démo sur un autre port : $other_port"
    fi
  } >&2
  exit 1
fi
ok "Port $port libre"

# ── 2. Ephemeral key ────────────────────────────────────────────────────────────────────────────

section "🔑 Clé client éphémère"
if ! key_lines=$(uv run --quiet quiztonic hash-key --plain); then
  fail "La génération de la clé a échoué (uv run quiztonic hash-key --plain)."
  exit 1
fi
api_key=${key_lines%%$'\n'*}
key_hash=${key_lines#*$'\n'}
hash_re='^[0-9a-f]{64}$'
if [[ $api_key != qt_* ]] || ! [[ $key_hash =~ $hash_re ]]; then
  fail "Sortie inattendue de quiztonic hash-key --plain."
  exit 1
fi
ok "Clé générée ; seule son empreinte est transmise au serveur."

# ── 3. Server ───────────────────────────────────────────────────────────────────────────────────

section "🚀 Démarrage du serveur"
tmp_root=${TMPDIR:-/tmp}
log_dir=$(mktemp -d "${tmp_root%/}/quiztonic-demo.XXXXXX")
log_file="$log_dir/server.log"
if ((use_color)); then
  uvicorn_colors=--use-colors server_no_color=''
else
  uvicorn_colors=--no-use-colors server_no_color=1
fi
info "uvicorn sur $base_url, rechargé à chaque modification de src/"

# Job control gives the server its own process group: Ctrl+C reaches only this script, whose
# trap then stops the whole group (uv, the reload supervisor and the worker) and frees the port.
set -m
QUIZTONIC_API_KEY_HASHES="$key_hash" \
  QUIZTONIC_DEMO_ENABLED=true \
  QUIZTONIC_DEMO__REVIEW_DIR="$review_dir" \
  QUIZTONIC_LOG_FORMAT="${QUIZTONIC_LOG_FORMAT:-console}" \
  NO_COLOR="$server_no_color" \
  PYTHONUNBUFFERED=1 \
  uv run --env-file .env uvicorn quiztonic.api.app:create_app --factory \
  --host 127.0.0.1 --port "$port" --reload --reload-dir src --no-access-log "$uvicorn_colors" \
  </dev/null >"$log_file" 2>&1 &
server_pid=$!
set +m

startup_failed() {
  clear_line
  fail "$1"
  {
    printf '\n   %sDernières lignes du journal du serveur :%s\n' "$dim" "$reset"
    tail -n 30 "$log_file" | sed 's/^/   │ /'
  } >&2
  exit 1
}

# ── 4. Readiness ────────────────────────────────────────────────────────────────────────────────

frames=('⠋' '⠙' '⠹' '⠸' '⠼' '⠴' '⠦' '⠧' '⠇' '⠏')
((is_tty)) || info "⏳ Attente de /v1/ready (${ready_timeout} s au plus)…"
started=$SECONDS
tick=0
while :; do
  if ! kill -0 "$server_pid" 2>/dev/null; then
    startup_failed "Le serveur s'est arrêté pendant le démarrage."
  fi
  # With --reload, the supervisor outlives a worker that crashed while loading the app (bad
  # setting, broken import): a Python traceback before readiness fails fast instead of waiting
  # for the timeout.
  if grep -q '^Traceback (most recent call last):' "$log_file"; then
    sleep 0.5 # let the rest of the traceback reach the log
    startup_failed "Le serveur a planté au démarrage."
  fi
  status=$(curl -s -o "$log_dir/ready.json" -w '%{http_code}' --max-time 1 "$base_url/v1/ready" ||
    true)
  [[ $status == 200 ]] && break
  if [[ $status == 503 ]]; then
    # The catalog check runs before the server accepts requests: a 503 will not fix itself.
    startup_failed "Le serveur répond, mais le contrôle du catalogue OpenRouter échoue : $(cat "$log_dir/ready.json")"
  fi
  elapsed=$((SECONDS - started))
  if ((elapsed >= ready_timeout)); then
    startup_failed "Le serveur n'est pas prêt après ${ready_timeout} s (READY_TIMEOUT)."
  fi
  if ((is_tty)); then
    printf '\r   %s%s%s Attente de /v1/ready… %s%2d s%s' \
      "$cyan" "${frames[tick % 10]}" "$reset" "$dim" "$elapsed" "$reset"
  fi
  tick=$((tick + 1))
  sleep 0.2
done
clear_line
ok "Serveur prêt en $((SECONDS - started)) s (/v1/ready)"

# Free check that the server accepts the ephemeral key: an empty quiz request is refused by
# validation (422) after authentication, before any model call; a 401 means the hash was ignored.
auth_status=$(printf 'Authorization: Bearer %s\n' "$api_key" |
  curl -s -o /dev/null -w '%{http_code}' --max-time 5 -X POST "$base_url/v1/quizzes" \
    -H @- -H 'Content-Type: application/json' -d '{}' || true)
if [[ $auth_status != 422 ]]; then
  startup_failed "Le serveur refuse la clé éphémère (HTTP $auth_status au lieu de 422)."
fi
ok "Clé acceptée par le serveur (contrôle gratuit, sans appel de modèle)"
# The live logs start after the startup lines and the access line of this check; counting lines
# (not following from the end) keeps every request made from here on.
sleep 0.3
logs_from=$(($(wc -l <"$log_file") + 1))

# ── 5. Banner ───────────────────────────────────────────────────────────────────────────────────

copied=0
if ((is_tty)); then
  if command -v pbcopy >/dev/null 2>&1; then
    printf '%s' "$api_key" | pbcopy 2>/dev/null && copied=1
  elif command -v wl-copy >/dev/null 2>&1; then
    printf '%s' "$api_key" | wl-copy 2>/dev/null && copied=1
  elif command -v xclip >/dev/null 2>&1; then
    printf '%s' "$api_key" | xclip -selection clipboard 2>/dev/null && copied=1
  fi
fi

rule='════════════════════════════════════════════════════════════════════'
printf '\n%s%s%s\n\n' "$green" "$rule" "$reset"
printf '   %s🎉 QuizTonic est prêt !%s\n\n' "$bold" "$reset"
printf '   🌐 Page de démo   %s%s/demo%s\n' "$cyan" "$base_url" "$reset"
printf '   📖 API            %s/docs\n' "$base_url"
if [[ -n $review_dir ]]; then
  printf '   📝 Relectures     %s (sur cette machine seulement)\n' "$review_dir"
fi
printf '\n'
printf '   🔑 Clé client     %s%s%s\n' "$bold" "$api_key" "$reset"
if ((copied)); then
  printf '                     📋 copiée dans le presse-papiers : collez-la dans la page\n'
else
  printf '                     collez-la dans le champ « Clé client » de la page\n'
fi
printf '\n   ⏳ Cette clé ne vaut que pour ce serveur : elle meurt à son arrêt.\n'
printf '   💸 Chaque quiz généré consomme des crédits OpenRouter.\n'
printf '   🛑 Pour arrêter : %sCtrl+C%s\n' "$bold" "$reset"
printf '\n%s%s%s\n' "$green" "$rule" "$reset"

# ── 6. Browser ──────────────────────────────────────────────────────────────────────────────────

if ((open_browser)); then
  if [[ $(uname -s) == Darwin ]] && command -v open >/dev/null 2>&1; then
    open "$base_url/demo" >/dev/null 2>&1 || warn "Impossible d'ouvrir le navigateur."
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$base_url/demo" >/dev/null 2>&1 || warn "Impossible d'ouvrir le navigateur."
  fi
fi

# ── 7. Live logs until Ctrl+C ───────────────────────────────────────────────────────────────────

section "📜 Journaux du serveur"
printf '   %s(requêtes et rechargements, en direct ; Ctrl+C pour arrêter)%s\n\n' "$dim" "$reset"
tail -n "+$logs_from" -f "$log_file" &
tail_pid=$!

server_status=0
{ wait "$server_pid"; } 2>/dev/null || server_status=$?
fail "Le serveur s'est arrêté de lui-même (code $server_status)."
exit 1
