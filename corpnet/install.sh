#!/usr/bin/env bash
# Install Company Net. Run as root: bash install.sh
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)

install -D -m 0755 "$HERE/corpnet-helper" /usr/local/libexec/corpnet-helper
install -D -m 0755 "$HERE/corpnet.py" /usr/local/bin/corpnet-gui
install -d -m 0755 /etc/corpnet
if [ -f /etc/corpnet/corpnet.conf ]; then
  echo "kept /etc/corpnet/corpnet.conf"
else
  install -m 0644 "$HERE/corpnet.conf" /etc/corpnet/corpnet.conf
fi
install -D -m 0644 "$HERE/corpnet.desktop" /usr/share/applications/corpnet.desktop

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database -q || true
fi

echo "installed: corpnet-gui, corpnet-helper, /etc/corpnet/corpnet.conf"
