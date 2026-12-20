#!/usr/bin/env bash
# Run only from a throw-away checkout with dependencies already installed.
set -euo pipefail
cd "$(dirname "$0")/.."
for root in . backend; do
  for f in .env .env.testing bootstrap/cache/config.php; do
    if [[ -e "$root/$f" ]]; then echo "Refusing configured tree ($root/$f)" >&2; exit 1; fi
  done
done
if [[ $(ulimit -Sn) -lt 15000 ]]; then ulimit -Sn 15000; fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
if unshare -Urn true 2>/dev/null; then
  runner=(unshare -Urn bash -ec 'ip link set lo up; exec "$@"' --)
else
  [[ ${RUNNER_ENVIRONMENT:-} = github-hosted && $EUID != 0 ]] || exit 78
  runner=(sudo -n unshare -n -- /bin/bash -ec '/usr/sbin/ip link set lo up; exec /usr/bin/setpriv --reuid="$1" --regid="$2" --clear-groups "${@:3}"' -- "$(id -u)" "$(id -g)")
fi
"${runner[@]}" env -i HOME="$work" TMPDIR="$work" PATH="$PATH" LANG=C.UTF-8 CI=true \
  PUB_CACHE="${PUB_CACHE:-$HOME/.pub-cache}" PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}" \
  APP_ENV=testing APP_KEY="base64:$(openssl rand -base64 32)" CACHE_STORE=array \
  MAIL_MAILER=array SESSION_DRIVER=array QUEUE_CONNECTION=sync DB_CONNECTION=sqlite DB_DATABASE=:memory: \
  DB_URL='' BCRYPT_ROUNDS=4 PYTHONDONTWRITEBYTECODE=1 bash quality/suite.sh
