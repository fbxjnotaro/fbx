#!/usr/bin/env bash
# Encrypted backups of production in Backblaze B2 with restic, the same model as TaskOff.
# Each copy holds the database and the server's .env files. Run as root on the server, in the production clone.
#   ./deploy/backup.sh setup          ask for the Backblaze key, make the first copy, install the nightly cron
#   ./deploy/backup.sh run            copy, expire old copies, prove that the new one restores (what cron runs)
#   ./deploy/backup.sh list           the copies there are
#   ./deploy/backup.sh test [ID]      restore a copy into a throwaway Postgres; production is not touched
#   ./deploy/backup.sh restore [ID]   replace the production database with a copy (default: the newest)
# How it works and what it does not cover: deploy/README.md, "Backups".
set -euo pipefail
shopt -s inherit_errexit

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${FBX_BACKUP_ENV:-/etc/fbx/backup.env}"
STATE_DIR="${FBX_BACKUP_STATE_DIR:-/var/lib/fbx-backup}"
PROJECT="${FBX_BACKUP_PROJECT:-fbx-prod}"
RESTIC_IMAGE="restic/restic:0.19.1"
LOG="$STATE_DIR/last-run.log"
# Kept on the server only, never in git. Not every one exists.
SERVER_FILES=(apps/core/.env apps/api/.env deploy/env.prod.local)
CRON_FILE="/etc/cron.d/fbx-backup"
WORK=""
STAGE=""
SCRATCH=""
CORE_STOPPED=0

say() { printf '%s\n' "$*"; }
die() { printf 'ERRO: %s\n' "$*" >&2; exit 1; }

compose() { docker compose -p "$PROJECT" -f "$ROOT/docker-compose.yml" -f "$ROOT/docker-compose.deploy.yml" "$@"; }
sql() { compose exec -T postgres psql -U fbx -d "$1" -v ON_ERROR_STOP=1 -qAtc "$2" </dev/null; }
restic() {
  docker run --rm -i --network "${FBX_BACKUP_NETWORK:-bridge}" --hostname "$PROJECT" --env-file "$ENV_FILE" \
    -v "${STAGE:-/var/empty}:/fbx:ro" -v "$PROJECT-backup-cache:/root/.cache/restic" "$RESTIC_IMAGE" --quiet "$@"
}
setting() { { grep -E "^$1=" "$ENV_FILE" 2>/dev/null || true; } | tail -n1 | cut -d= -f2-; }

# Runs on every exit, so a failure never leaves the site stopped or a dump on the disk.
cleanup() {
  local code=$?
  trap - EXIT
  set +e
  if [[ -n "$SCRATCH" ]]; then docker rm -fv "$SCRATCH" >/dev/null 2>&1; fi
  if [[ "$CORE_STOPPED" -eq 1 ]]; then compose start core web; fi
  if [[ -n "$WORK" ]]; then rm -rf "$WORK"; fi
  if [[ "$code" -ne 0 && "${COMMAND:-}" == run ]]; then alert; fi
  exit "$code"
}

alert() {
  local to
  to="$(setting BACKUP_ALERT_EMAIL)"
  [[ -n "$to" ]] || return 0
  compose exec -T core python -c '
import sys
from fbx_platform.mailer import send_email
send_email(sys.argv[1], "fbx: o backup falhou",
           f"O backup de {sys.argv[2]} falhou.\n\nNo servidor, veja o motivo em {sys.argv[3]}.", "pt")
' "$to" "$PROJECT" "$LOG" </dev/null || say "O e-mail de aviso também falhou."
}

prepare() {
  [[ -f "$ENV_FILE" ]] || die "falta a configuração. Corra: ./deploy/backup.sh setup"
  KEEP_DAYS="$(setting BACKUP_KEEP_DAYS)"
  # fbx remembers closed accounts for 90 days (account_closure.py). Older copies could bring them back.
  [[ "$KEEP_DAYS" =~ ^[0-9]+$ && "$KEEP_DAYS" -ge 1 && "$KEEP_DAYS" -le 89 ]] \
    || die "BACKUP_KEEP_DAYS tem de ser um número de 1 a 89"
  mkdir -p "$STATE_DIR"
  exec 9>"$STATE_DIR/lock"
  flock -n 9 || die "já há um backup ou um restauro a correr"
  WORK="$(mktemp -d)"
}

dump_database() {
  compose exec -T postgres pg_dump -U fbx -d fbx --format=custom --compress=0 </dev/null >"$1"
  [[ -s "$1" ]] || die "a cópia da base de dados saiu vazia"
}

# The dump at $1 and the server's .env files become one copy with the tag $2.
upload() {
  local file
  STAGE="$WORK/stage"
  rm -rf "$STAGE"
  mkdir "$STAGE"
  ln "$1" "$STAGE/fbx.dump"
  for file in "${SERVER_FILES[@]}"; do
    if [[ -f "$ROOT/$file" ]]; then cp "$ROOT/$file" "$STAGE/${file//\//_}"; fi
  done
  restic backup --tag "$2" /fbx </dev/null
}

download() {
  if [[ "$1" == latest ]]; then
    restic dump --tag daily latest /fbx/fbx.dump >"$2" </dev/null
  else
    restic dump "$1" /fbx/fbx.dump >"$2" </dev/null
  fi
}

# Restores a dump into a Postgres without network that is deleted right after.
prove() {
  SCRATCH="$(docker run -d --network none -e POSTGRES_USER=fbx -e POSTGRES_PASSWORD=fbx postgres:16-alpine)"
  local _ ready=0
  # -h: the image first starts a temporary server that only listens on the socket.
  for _ in $(seq 1 60); do
    if docker exec "$SCRATCH" pg_isready -q -h 127.0.0.1 -U fbx; then ready=1; break; fi
    sleep 1
  done
  [[ "$ready" -eq 1 ]] || die "o Postgres de teste não arrancou"
  docker exec -i "$SCRATCH" pg_restore -U fbx -d fbx --exit-on-error --no-owner <"$1"
  say "OK: a cópia restaura. $(docker exec "$SCRATCH" psql -U fbx -d fbx -v ON_ERROR_STOP=1 -qAtc \
    "select (select count(*) from users) || ' contas, ' || (select count(*) from events) || ' eventos'")."
  docker rm -fv "$SCRATCH" >/dev/null
  SCRATCH=""
}

cmd_run() {
  prepare
  say "--- $(date '+%Y-%m-%d %H:%M') $PROJECT"
  restic unlock
  # Also when nobody closes an account, which is the only time fbx itself forgets old ids.
  sql fbx "delete from closed_accounts where closed_at < now() - interval '90 days'" \
    || say "AVISO: os números antigos de contas apagadas não foram limpos."
  dump_database "$WORK/now.dump"
  upload "$WORK/now.dump" daily
  # --max-unused 0: nothing of an expired copy may stay behind inside a newer file.
  restic forget --group-by "" --keep-within "${KEEP_DAYS}d" --prune --max-unused 0
  restic check
  download latest "$WORK/back.dump"
  prove "$WORK/back.dump"
  say "Backup feito. As cópias ficam $KEEP_DAYS dias."
}

cmd_list() { prepare; restic snapshots </dev/null; }

cmd_test() { prepare; download "${1:-latest}" "$WORK/back.dump"; prove "$WORK/back.dump"; }

# Ids of accounts that were closed, read from a dump. Older dumps do not have the table.
closed_accounts() {
  local contents
  contents="$(compose exec -T postgres pg_restore --list <"$1")"
  if [[ "$contents" == *"TABLE DATA public closed_accounts"* ]]; then
    compose exec -T postgres pg_restore --data-only -t closed_accounts -f - <"$1" \
      | awk -F'\t' '/^COPY /{on=1; next} /^\\\.$/{on=0} on{print $1}'
  fi
}

cmd_restore() {
  local id="${1:-latest}" answer ids
  prepare
  say "Isto substitui a base de dados de $PROJECT pela cópia: $id. O site para durante o restauro."
  read -rp "Escreva RESTAURAR para continuar: " answer
  [[ "$answer" == RESTAURAR ]] || die "cancelado, nada mudou"

  download "$id" "$WORK/chosen.dump"
  download latest "$WORK/latest.dump"
  say "Parar o site e guardar o estado atual…"
  CORE_STOPPED=1
  compose stop core web
  dump_database "$WORK/now.dump"
  upload "$WORK/now.dump" before-restore

  # All the work happens beside the live database. Until the swap, any failure leaves it as it was.
  sql postgres "drop database if exists fbx_restore"
  sql postgres "create database fbx_restore owner fbx"
  compose exec -T postgres pg_restore -U fbx -d fbx_restore --exit-on-error --no-owner <"$WORK/chosen.dump"
  ids="$( { closed_accounts "$WORK/now.dump"; closed_accounts "$WORK/latest.dump"; } | sort -u)"
  say "Atualizar a estrutura e voltar a apagar as contas fechadas depois da cópia…"
  compose run --rm --no-deps -T -e DATABASE_URL=postgresql+psycopg://fbx:fbx@postgres:5432/fbx_restore core \
    sh -c "uv run --frozen --no-sync alembic upgrade head >&2 && python -m fbx_platform.cli erase-closed-accounts" <<<"$ids"

  sql postgres "select pg_terminate_backend(pid) from pg_stat_activity where datname in ('fbx', 'fbx_restore')" >/dev/null
  compose exec -T postgres psql -U fbx -d postgres -v ON_ERROR_STOP=1 -q --single-transaction \
    -c "alter database fbx rename to fbx_before_restore" \
    -c "alter database fbx_restore rename to fbx" </dev/null
  sql postgres "drop database fbx_before_restore"
  say "Restaurado. O estado anterior ficou no Backblaze com a etiqueta before-restore."
  say "Pagamentos feitos depois da cópia só existem no Stripe: compare as assinaturas em ./deploy/check-plus.sh $PROJECT"
}

# Reads the key from stdin, never from the arguments, which other users of the server can see.
B2_LOOKUP='
import base64, json, os, sys, urllib.error, urllib.request
key_id, key, bucket = (sys.stdin.readline().strip() for _ in range(3))
def call(url, auth, body=None):
    request = urllib.request.Request(url, data=body and json.dumps(body).encode(),
                                     headers={"Authorization": auth, "User-Agent": "fbx-backup"})
    try:
        return json.load(urllib.request.urlopen(request, timeout=30))
    except urllib.error.HTTPError as error:
        sys.exit(f"ERRO: o Backblaze recusou a key (HTTP {error.code}).")
basic = "Basic " + base64.b64encode(f"{key_id}:{key}".encode()).decode()
account = call(sys.argv[1] + "/b2api/v4/b2_authorize_account", basic)
api = account["apiInfo"]["storageApi"]
allowed = [b["name"] for b in api["allowed"].get("buckets") or []]
if not bucket and len(allowed) == 1:
    bucket = allowed[0]
if not bucket:
    sys.exit("ERRO: esta key serve para vários buckets. Corra o setup de novo e escreva o nome do bucket.")
if allowed and bucket not in allowed:
    sys.exit("ERRO: esta key não dá acesso a esse bucket.")
missing = {"listFiles", "readFiles", "writeFiles", "deleteFiles"} - set(api["allowed"]["capabilities"])
if missing:
    sys.exit("ERRO: a key precisa de Read and Write. Falta: " + ", ".join(sorted(missing)))
if "listBuckets" in api["allowed"]["capabilities"]:
    found = call(api["apiUrl"] + "/b2api/v4/b2_list_buckets", account["authorizationToken"],
                 {"accountId": account["accountId"], "bucketName": bucket})["buckets"]
    if not found:
        sys.exit("ERRO: esse bucket não existe.")
    if found[0]["bucketType"] == "allPublic":
        sys.exit("ERRO: o bucket é público. No Backblaze, mude-o para Private.")
    # The S3 API only hides deleted files. Without this rule, expired copies would stay forever.
    if not any(r["fileNamePrefix"] == "" and r.get("daysFromHidingToDeleting") for r in found[0]["lifecycleRules"]):
        sys.exit("ERRO: no Backblaze, em Buckets > Lifecycle Settings, escolha "
                 "\"Keep only the last version of the file\" e corra o setup de novo.")
else:
    print("AVISO: a key não deixa ver as definições do bucket. Confirme que é Private e que Lifecycle Settings "
          "está em \"Keep only the last version of the file\".", file=sys.stderr)
print(api["s3ApiUrl"], bucket)
'

# A new server has no .env files, and the deploy needs them. Existing ones stay.
recover_files() {
  local file contents
  contents="$(restic ls --tag daily latest </dev/null)"
  for file in "${SERVER_FILES[@]}"; do
    if [[ ! -e "$ROOT/$file" ]] && grep -qxF "/fbx/${file//\//_}" <<<"$contents"; then
      (umask 077; restic dump --tag daily latest "/fbx/${file//\//_}" >"$ROOT/$file" </dev/null)
      say "Recuperado: $file"
    fi
  done
}

cmd_setup() {
  local key_id key bucket email password found endpoint days recovering=0 code=0
  [[ "$(id -u)" -eq 0 ]] || die "corra como root: sudo ./deploy/backup.sh setup"
  [[ -d /etc/cron.d ]] || die "falta o cron neste servidor"
  command -v flock >/dev/null || die "falta o comando flock neste servidor"
  password="$(setting RESTIC_PASSWORD)"
  days="$(setting BACKUP_KEEP_DAYS)"
  read -rp "Backblaze keyID: " key_id
  read -rsp "Backblaze applicationKey (não aparece ao colar): " key; echo
  read -rp "Nome do bucket (Enter se a key for só de um bucket): " bucket
  read -rp "E-mail para avisar se um backup falhar: " email
  [[ -n "$key_id" && -n "$key" && "$email" == *@* ]] || die "faltou a keyID, a applicationKey ou o e-mail"
  if [[ -z "$password" ]]; then
    read -rsp "Senha do backup (Enter na primeira vez; só se escreve num servidor novo): " password; echo
    if [[ -n "$password" ]]; then recovering=1; else password="$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')"; fi
  fi
  if [[ "$recovering" -eq 0 && -z "$(compose ps -q --status running core)" ]]; then
    die "o $PROJECT não está a correr neste servidor"
  fi
  found="$(printf '%s\n%s\n%s\n' "$key_id" "$key" "$bucket" \
    | docker run --rm -i --network "${FBX_BACKUP_NETWORK:-bridge}" python:3.12-alpine python -c "$B2_LOOKUP" "${FBX_B2_API:-https://api.backblazeb2.com}")" || exit 1
  read -r endpoint bucket <<<"$found"
  say "Bucket $bucket, em $endpoint"

  (
    umask 077
    mkdir -p "$(dirname "$ENV_FILE")"
    cat >"$ENV_FILE.new" <<ENV
RESTIC_REPOSITORY=s3:$endpoint/$bucket/$PROJECT
RESTIC_PASSWORD=$password
AWS_ACCESS_KEY_ID=$key_id
AWS_SECRET_ACCESS_KEY=$key
BACKUP_ALERT_EMAIL=$email
BACKUP_KEEP_DAYS=${days:-30}
ENV
  )
  mv "$ENV_FILE.new" "$ENV_FILE"

  restic cat config </dev/null >/dev/null 2>&1 || code=$?
  if [[ "$code" -eq 10 && "$recovering" -eq 0 ]]; then
    restic init </dev/null
  elif [[ "$code" -eq 10 ]]; then
    rm -f "$ENV_FILE"
    die "ainda não há cópias neste bucket. Corra o setup de novo e, na senha do backup, carregue só em Enter."
  elif [[ "$code" -eq 12 ]]; then
    # A new random password must not be kept: the next setup has to ask for the real one.
    rm -f "$ENV_FILE"
    die "já há cópias neste bucket, com outra senha. Corra o setup de novo e escreva a senha do backup."
  elif [[ "$code" -ne 0 ]]; then
    restic cat config </dev/null >/dev/null || true
    rm -f "$ENV_FILE"
    die "não foi possível abrir as cópias no Backblaze (código $code)"
  fi
  if [[ "$recovering" -eq 1 ]]; then
    recover_files
    say "Ligado às cópias. Agora, por esta ordem: ./deploy/deploy-prod.sh, ./deploy/backup.sh restore, ./deploy/backup.sh setup"
    return 0
  fi

  say ""
  say "GUARDE ESTA SENHA fora do servidor, no seu gestor de senhas. Sem ela as cópias não se abrem:"
  say "    $password"
  say ""
  cmd_run
  # A file of its own, so the cron jobs of other products stay untouched.
  printf 'PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin\n17 3 * * * root %q run >%q 2>&1\n' \
    "$ROOT/deploy/backup.sh" "$LOG" >"$CRON_FILE"
  chmod 644 "$CRON_FILE"
  say "Pronto: backup todas as noites às 03:17. O último resultado fica em $LOG"
}

main() {
  umask 077
  COMMAND="${1:-}"
  trap cleanup EXIT
  case "$COMMAND" in
    setup | run | list) "cmd_$COMMAND" ;;
    test | restore) "cmd_$COMMAND" "${2:-latest}" ;;
    *) sed -n '2,9p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; COMMAND=""; exit 2 ;;
  esac
}

# On one line: a deploy may replace this file while it runs.
main "$@"; exit
