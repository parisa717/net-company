#!/usr/bin/env bash
# Install Company Net. Run as root: sudo bash install.sh
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)

fatal() {
  echo "error: $*" >&2
  exit 1
}

# Package names differ between Fedora and Debian based systems.
pkg_hint() {
  if command -v dnf >/dev/null 2>&1; then
    echo "sudo dnf install python3-gobject gtk3 polkit iproute"
  elif command -v apt-get >/dev/null 2>&1; then
    echo "sudo apt install python3-gi gir1.2-gtk-3.0 policykit-1 iproute2"
  else
    echo "install PyGObject, GTK 3, polkit and iproute with your package manager"
  fi
}

[ "$(id -u)" -eq 0 ] || fatal "run with root: sudo bash $0"
command -v ip >/dev/null 2>&1 || fatal "missing 'ip' command. Run: $(pkg_hint)"
[ -x /usr/bin/pkexec ] || fatal "missing pkexec. Run: $(pkg_hint)"
python3 -c 'import gi; gi.require_version("Gtk", "3.0")' 2>/dev/null ||
  fatal "missing Python GTK 3 bindings. Run: $(pkg_hint)"

if [ -f /etc/fedora-release ]; then
  echo "detected: Fedora"
elif [ -f /etc/debian_version ]; then
  echo "detected: Debian or Ubuntu"
fi

install -D -m 0755 "$HERE/corpnet-helper" /usr/local/libexec/corpnet-helper
install -D -m 0755 "$HERE/corpnet.py" /usr/local/bin/corpnet-gui
install -D -m 0755 "$HERE/corpnet-proton" /usr/local/bin/corpnet-proton
install -d -m 0755 /etc/corpnet
install -d -m 0755 /var/lib/corpnet
if [ -f /etc/corpnet/corpnet.conf ]; then
  echo "kept /etc/corpnet/corpnet.conf"
else
  install -m 0644 "$HERE/corpnet.conf" /etc/corpnet/corpnet.conf
fi
install -D -m 0644 "$HERE/corpnet.desktop" /usr/share/applications/corpnet.desktop

# Re-apply the routes after every VPN reconnect: one NetworkManager hook,
# and a timer as a safety net.
install -D -m 0755 "$HERE/corpnet-dispatch" /etc/NetworkManager/dispatcher.d/90-corpnet
chown root:root /etc/NetworkManager/dispatcher.d/90-corpnet
chmod 0755 /etc/NetworkManager/dispatcher.d/90-corpnet
install -D -m 0644 "$HERE/corpnet.service" /etc/systemd/system/corpnet.service
install -D -m 0644 "$HERE/corpnet.timer" /etc/systemd/system/corpnet.timer
install -D -m 0644 "$HERE/corpnet-proton-guard.service" /etc/systemd/system/corpnet-proton-guard.service
install -D -m 0644 "$HERE/corpnet-proton-guard.timer" /etc/systemd/system/corpnet-proton-guard.timer
if command -v systemctl >/dev/null 2>&1; then
  systemctl daemon-reload
  systemctl enable --now corpnet.timer
  systemctl enable --now corpnet-proton-guard.timer
fi

# Fedora uses SELinux. Give the helper and the GUI a normal binary label.
if command -v restorecon >/dev/null 2>&1; then
  restorecon /usr/local/libexec/corpnet-helper /usr/local/bin/corpnet-gui \
    /usr/local/bin/corpnet-proton 2>/dev/null || true
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database -q || true
fi

echo "installed: corpnet-gui, corpnet-helper, corpnet-proton, dispatcher hook,"
echo "           corpnet.timer, corpnet-proton-guard.timer, /etc/corpnet/corpnet.conf"
