#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
PKG="keystone-kappers"
ARCH="$(dpkg --print-architecture)"
cd "$ROOT"
VERSION="${VERSION:-$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')}"
BUILD_DIR="$ROOT/build/deb"
PYI_WORK="$BUILD_DIR/pyinstaller-work"
PYI_DIST="$BUILD_DIR/pyinstaller-dist"
PYI_SPEC="$BUILD_DIR/pyinstaller-spec"
STAGE="$BUILD_DIR/root"
DEB_DIR="$ROOT/deb"
DEB_FILE="$DEB_DIR/${PKG}_${VERSION}_${ARCH}.deb"
LOG="$BUILD_DIR/pyinstaller.log"

command -v pyinstaller >/dev/null 2>&1 || {
    echo "Falta PyInstaller. Instálalo con: python3 -m pip install --user --break-system-packages pyinstaller" >&2
    exit 1
}

rm -rf "$BUILD_DIR"
mkdir -p "$PYI_WORK" "$PYI_DIST" "$PYI_SPEC" "$STAGE" "$DEB_DIR"

echo "Compilando juego con PyInstaller..."
pyinstaller \
    --noconfirm \
    --clean \
    --windowed \
    --onefile \
    --name juego \
    --paths "$ROOT" \
    --hidden-import pygame \
    --exclude-module cv2 \
    --exclude-module numpy \
    --exclude-module opencv_python \
    --exclude-module opencv_python_headless \
    --exclude-module scipy \
    --distpath "$PYI_DIST" \
    --workpath "$PYI_WORK/juego" \
    --specpath "$PYI_SPEC" \
    "$ROOT/main.py" >"$LOG" 2>&1 || {
        tail -n 60 "$LOG" >&2
        exit 1
    }

echo "Compilando editor con PyInstaller..."
pyinstaller \
    --noconfirm \
    --clean \
    --windowed \
    --onefile \
    --name editor \
    --paths "$ROOT" \
    --hidden-import PyQt6.QtSvg \
    --distpath "$PYI_DIST" \
    --workpath "$PYI_WORK/editor" \
    --specpath "$PYI_SPEC" \
    "$ROOT/main_editor.py" >"$LOG" 2>&1 || {
        tail -n 60 "$LOG" >&2
        exit 1
    }

install -d \
    "$STAGE/DEBIAN" \
    "$STAGE/usr/bin" \
    "$STAGE/usr/lib/$PKG" \
    "$STAGE/usr/share/$PKG/niveles" \
    "$STAGE/usr/share/applications" \
    "$STAGE/usr/share/icons/hicolor/256x256/apps" \
    "$STAGE/usr/share/doc/$PKG"

install -m 755 "$PYI_DIST/juego" "$STAGE/usr/lib/$PKG/juego"
install -m 755 "$PYI_DIST/editor" "$STAGE/usr/lib/$PKG/editor"

install -m 755 "$ROOT/packaging/keystone-launch.sh" "$STAGE/usr/lib/$PKG/keystone-launch.sh"
install -m 755 "$ROOT/packaging/keystone-kappers.sh" "$STAGE/usr/bin/keystone-kappers"
install -m 755 "$ROOT/packaging/keystone-kappers-editor.sh" "$STAGE/usr/bin/keystone-kappers-editor"

install -m 644 "$ROOT/packaging/keystone-kappers.desktop" "$STAGE/usr/share/applications/keystone-kappers.desktop"
install -m 644 "$ROOT/packaging/keystone-kappers-editor.desktop" "$STAGE/usr/share/applications/keystone-kappers-editor.desktop"
install -m 644 "$ROOT/icon.png" "$STAGE/usr/share/icons/hicolor/256x256/apps/keystone-kappers.png"
install -m 644 "$ROOT/README.md" "$STAGE/usr/share/doc/$PKG/README.md"

cp -a "$ROOT/Level01.json" "$ROOT/icon.png" "$ROOT/assets" "$ROOT/resources" "$STAGE/usr/share/$PKG/"
cp -a "$ROOT"/niveles/screen*.json "$STAGE/usr/share/$PKG/niveles/"

(
    cd "$STAGE/usr/share/$PKG"
    {
        sha256sum Level01.json
        find niveles -type f -print0 | sort -z | xargs -0 sha256sum
    } | sha256sum | cut -d' ' -f1 > data_version
)

INSTALLED_SIZE="$(du -sk "$STAGE" | cut -f1)"

cat > "$STAGE/DEBIAN/control" <<EOF
Package: $PKG
Version: $VERSION
Section: games
Priority: optional
Architecture: $ARCH
Installed-Size: $INSTALLED_SIZE
Depends: libc6, libgl1, libegl1, libx11-6, libxext6, libxrender1, libxkbcommon0, libxkbcommon-x11-0, libxcb1, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1, libfontconfig1, libfreetype6, libdbus-1-3, libasound2t64 | libasound2
Maintainer: EdFasano70 <edfasano70@gmail.com>
Homepage: https://github.com/edfasano70/keystone-kappers-tribute
Description: Juego y editor de niveles de Keystone Kappers Tribute
 Incluye el juego de plataformas en pygame y el editor de niveles en PyQt6.
 Permite crear bloques, pantallas, conexiones y teleports, y jugar el
 proyecto guardado en Level01.json.
EOF

(
    cd "$STAGE"
    find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums
)

rm -f "$DEB_FILE"
dpkg-deb --build --root-owner-group "$STAGE" "$DEB_FILE"

echo "Paquete creado: $DEB_FILE"
dpkg-deb --info "$DEB_FILE"
