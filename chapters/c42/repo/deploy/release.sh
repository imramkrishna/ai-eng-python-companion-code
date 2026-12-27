#!/usr/bin/env bash
# Blue/green releases for Atlas on one VPS. Run as root:
#   release.sh deploy <git-sha>    build, migrate, start idle slot, switch traffic
#   release.sh rollback            send traffic back to the previous slot
set -euo pipefail

ROOT=/srv/atlas
DOMAIN=https://atlas.example.com
declare -A PORT=([blue]=8100 [green]=8101)

active_slot() { cat "$ROOT/active-slot" 2>/dev/null || echo blue; }
other_slot() { if [[ $1 == blue ]]; then echo green; else echo blue; fi; }
as_atlas() { sudo -u atlas "$@"; }

switch_traffic() {  # point nginx at a slot; reload is graceful
    local slot=$1
    echo "server 127.0.0.1:${PORT[$slot]};" > /etc/atlas/upstream.conf
    nginx -t -q
    systemctl reload nginx
    echo "$slot" > "$ROOT/active-slot"
    ln -sfn "$(readlink -f "$ROOT/slots/$slot")" "$ROOT/current"
    systemctl restart atlas-worker atlas-beat  # warm shutdown, then new code
}

deploy() {
    local sha=$1 rel="$ROOT/releases/$1"
    local idle
    idle=$(other_slot "$(active_slot)")
    echo "==> release $sha into slot $idle"

    if [[ ! -d $rel ]]; then  # 1. build: code + locked venv + static files
        as_atlas git -C "$ROOT/repo" fetch --quiet origin
        as_atlas mkdir -p "$rel"
        as_atlas git -C "$ROOT/repo" archive "$sha" | as_atlas tar -x -C "$rel"
        (cd "$rel" && as_atlas uv sync --locked --no-dev --no-editable --quiet)
        (cd "$rel/web" && as_atlas ../.venv/bin/python manage.py collectstatic \
            --noinput -v0)
    fi

    # 2. migrate while the old slot still serves (migrations must be backward
    #    compatible: expand now, contract in a later release)
    #    systemd-run gives the one-off command the same user and env as the units
    systemd-run --quiet --wait --pipe --collect --uid=atlas \
        --property=EnvironmentFile=/etc/atlas/atlas.env \
        --working-directory="$rel/web" \
        "$rel/.venv/bin/python" manage.py migrate --noinput

    # 3. start the new code on the idle slot and test it before users see it
    ln -sfn "$rel" "$ROOT/slots/$idle"
    printf 'ATLAS_RELEASE=%s\nPORT=%s\n' "$sha" "${PORT[$idle]}" \
        > "/etc/atlas/slot-$idle.env"
    systemctl restart "atlas-web@$idle"
    "$rel/.venv/bin/python" "$rel/deploy/smoke.py" \
        "http://127.0.0.1:${PORT[$idle]}" "$sha" --timeout 60

    # 4. switch, then check through the public URL (nginx + TLS + DNS)
    switch_traffic "$idle"
    "$rel/.venv/bin/python" "$rel/deploy/smoke.py" "$DOMAIN" "$sha" ||
        { echo "public smoke test failed: rolling back"; rollback; exit 1; }
    echo "==> $sha live on $idle; previous slot kept running for rollback"
}

rollback() {
    local back
    back=$(other_slot "$(active_slot)")
    echo "==> rolling back to slot $back"
    switch_traffic "$back"
}

case ${1:-} in
    deploy) deploy "${2:?usage: release.sh deploy <git-sha>}" ;;
    rollback) rollback ;;
    *) echo "usage: release.sh deploy <sha> | rollback" >&2; exit 2 ;;
esac
