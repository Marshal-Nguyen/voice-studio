#!/bin/sh
# Sets the engine up in /data on the first start and whenever the image, the chosen parts or the GPU change, then
# serves the API.
set -eu
if [ $# -gt 0 ]; then
    exec "$@"
fi
if [ ! -w "$MIMVOX_DATA" ]; then
    echo "mimvox: cannot write to $MIMVOX_DATA; give the folder to user $(id -u): chown $(id -u):$(id -g) <folder>" >&2
    exit 1
fi

tools=/usr/local/lib/mimvox/tools/setup
runtime="$MIMVOX_DATA/runtime.toml"
stamp="$MIMVOX_DATA/docker-setup.txt"
want="$(sed '/^#/d' "$tools/runtime_version.txt") $MIMVOX_COMPONENTS ${MIMVOX_BACKEND:-}"
set -- --data-dir "$MIMVOX_DATA" --yes --skip-toolchain --components "$MIMVOX_COMPONENTS"
if [ -n "${MIMVOX_BACKEND:-}" ]; then
    set -- "$@" --backend "$MIMVOX_BACKEND"
elif nvidia-smi -L > /dev/null 2>&1; then
    set -- "$@" --gpu
    if grep -q '^backend = "cpu"' "$runtime" 2> /dev/null; then
        rm -f "$stamp"
    fi
fi
if [ ! -f "$runtime" ] || [ "$(cat "$stamp" 2> /dev/null)" != "$want" ]; then
    python3 "$tools/setup.py" "$@"
    echo "$want" > "$stamp"
fi

mimvox-server token show > /dev/null
exec mimvox-server --bind 0.0.0.0:8765
