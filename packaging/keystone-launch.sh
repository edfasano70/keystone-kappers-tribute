#!/bin/sh
set -eu

APP_DIR="${KEYSTONE_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/keystone-kappers}"
SHARE_DIR="${KEYSTONE_SHARE_DIR:-/usr/share/keystone-kappers}"

mkdir -p "$APP_DIR/assets" "$APP_DIR/resources"

cp -a "$SHARE_DIR/assets/." "$APP_DIR/assets/"
cp -a "$SHARE_DIR/resources/." "$APP_DIR/resources/"
cp -a "$SHARE_DIR/icon.png" "$APP_DIR/"

DATA_VERSION="$(cat "$SHARE_DIR/data_version" 2>/dev/null || true)"
INSTALLED_DATA_VERSION="$(cat "$APP_DIR/.data_version" 2>/dev/null || true)"
if [ -n "$DATA_VERSION" ] && [ "$DATA_VERSION" != "$INSTALLED_DATA_VERSION" ]; then
    cp -a "$SHARE_DIR/Level01.json" "$APP_DIR/"
    mkdir -p "$APP_DIR/niveles"
    cp -a "$SHARE_DIR/niveles/." "$APP_DIR/niveles/"
    printf '%s\n' "$DATA_VERSION" > "$APP_DIR/.data_version"
fi

if [ ! -f "$APP_DIR/Level01.json" ]; then
    cp -a "$SHARE_DIR/Level01.json" "$APP_DIR/"
fi

if [ ! -d "$APP_DIR/niveles" ]; then
    cp -a "$SHARE_DIR/niveles" "$APP_DIR/"
fi

export KEYSTONE_BASE_DIR="$APP_DIR"
exec "$@"
