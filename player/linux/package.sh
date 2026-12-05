#!/usr/bin/env bash
# The Linux packages for the player build. Built by .github/workflows/release.yml:
#     bash player/linux/package.sh 1.0.0
# It wraps "dist/AI Arcade" (made by player/build.py) two ways:
#   dist/ai-arcade_<version>_amd64.deb            Ubuntu/Debian: double-click to install; "AI Arcade" in the menu
#   dist/ai-arcade-<version>-linux-x86_64.tar.gz   any other Linux: unpack, then run ./ai-arcade
# The player's data and settings live in ~/.local/share/ai-arcade, which an update never touches.
set -euo pipefail
version="${1:?give the version, for example 1.0.0}"
root="$(cd "$(dirname "$0")/../.." && pwd)"
bundle="$root/dist/AI Arcade"
package="$root/dist/deb"

# The start command, for the menu and for the .tar.gz (it finds the bundle next to itself).
cat > "$bundle/ai-arcade" <<'START'
#!/bin/sh
here="$(dirname "$(readlink -f "$0")")"
exec "$here/runtime/bin/python3" "$here/app/player/launcher.py" "$@"
START
chmod 755 "$bundle/ai-arcade"

rm -rf "$package"
mkdir -p "$package/DEBIAN" "$package/opt" "$package/usr/bin" "$package/usr/share/applications"
cp -a "$bundle" "$package/opt/ai-arcade"
ln -s /opt/ai-arcade/ai-arcade "$package/usr/bin/ai-arcade"
cat > "$package/usr/share/applications/ai-arcade.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=AI Arcade
Comment=Three AI games: Midnight Mansion, Fridge Wars and Quiz Showdown
Exec=ai-arcade
Icon=applications-games
Terminal=false
Categories=Game;
DESKTOP
size="$(du -sk "$package/opt" | cut -f1)"
cat > "$package/DEBIAN/control" <<CONTROL
Package: ai-arcade
Version: $version
Architecture: amd64
Maintainer: AI Arcade student project <noreply@example.com>
Installed-Size: $size
Depends: libx11-6, xdg-utils
Section: games
Priority: optional
Description: AI Arcade: three AI games in your browser
 Midnight Mansion, Fridge Wars and Quiz Showdown. Opens a small window and the browser;
 closing the window stops the games. Needs your own model key (asked on first start).
CONTROL
dpkg-deb --build --root-owner-group "$package" "$root/dist/ai-arcade_${version}_amd64.deb"
tar -C "$root/dist" -czf "$root/dist/ai-arcade-${version}-linux-x86_64.tar.gz" --transform 's,^AI Arcade,ai-arcade,' "AI Arcade"
rm -rf "$package"
ls -lh "$root/dist"/*.deb "$root/dist"/*.tar.gz
