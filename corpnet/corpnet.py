#!/usr/bin/env python3
"""Company Net - one switch that keeps the company network reachable over a VPN."""

import subprocess
import threading
import urllib.parse

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

HELPER = "/usr/local/libexec/corpnet-helper"
PKEXEC = "/usr/bin/pkexec"


def gset(schema, key, value):
    subprocess.run(["gsettings", "set", schema, key, value], capture_output=True,
                   text=True, timeout=15, check=False)


def gnome_proxy_on(url, routes):
    """Put the proxy into the GNOME settings for the current user."""
    parsed = urllib.parse.urlparse(url)
    host, port = parsed.hostname or "", parsed.port or 0
    if not host or not port:
        return False
    if parsed.scheme.startswith("socks"):
        gset("org.gnome.system.proxy", "mode", "manual")
        gset("org.gnome.system.proxy.socks", "host", host)
        gset("org.gnome.system.proxy.socks", "port", str(port))
        gset("org.gnome.system.proxy.http", "host", "")
        gset("org.gnome.system.proxy.https", "host", "")
    else:
        gset("org.gnome.system.proxy", "mode", "manual")
        for part in ("http", "https"):
            gset("org.gnome.system.proxy." + part, "host", host)
            gset("org.gnome.system.proxy." + part, "port", str(port))
        gset("org.gnome.system.proxy.socks", "host", "")
    ignore = ["localhost", "127.0.0.1"] + [r for r in routes if r]
    gset("org.gnome.system.proxy", "ignore-hosts", str(ignore))
    return True


def gnome_proxy_off():
    gset("org.gnome.system.proxy", "mode", "none")


def read_status():
    """Run the helper without root and return a dict of its key=value lines."""
    try:
        out = subprocess.run(
            [HELPER, "status"], capture_output=True, text=True, timeout=15
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        return {"state": "error", "error": str(exc)}
    data = {}
    for line in out.splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            data[key.strip()] = value.strip()
    return data


class Window(Gtk.Window):
    def __init__(self):
        super().__init__(title="Company Net")
        self.set_default_size(420, 250)
        self.set_border_width(20)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.add(box)

        title = Gtk.Label(xalign=0)
        title.set_markup("<b><big>Company network</big></b>")
        box.add(title)

        hint = Gtk.Label(xalign=0)
        hint.set_line_wrap(True)
        hint.set_text("Company subnets go out the LAN card. Other traffic stays on the VPN.")
        hint.get_style_context().add_class("dim-label")
        box.add(hint)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.add(row)
        self.switch_label = Gtk.Label(label="Keep company network", xalign=0)
        row.pack_start(self.switch_label, True, True, 0)
        self.switch = Gtk.Switch()
        self.switch.connect("notify::active", self.on_switch)
        row.pack_end(self.switch, False, False, 0)

        self.info = Gtk.Label(xalign=0)
        self.info.set_line_wrap(True)
        self.info.set_selectable(True)
        box.add(self.info)

        box.add(Gtk.Separator())

        test_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        box.add(test_row)
        self.test_button = Gtk.Button(label="Test company network")
        self.test_button.connect("clicked", self.on_test)
        test_row.pack_start(self.test_button, False, False, 0)
        self.result = Gtk.Label(xalign=0)
        self.result.set_line_wrap(True)
        self.result.set_selectable(True)
        test_row.pack_start(self.result, True, True, 0)

        self.busy = False
        self.routes = []
        self.proxy_url = ""
        self.proxy_state = "none"
        self.refresh()

    # -- state -------------------------------------------------------------

    def refresh(self):
        data = read_status()
        state = data.get("state", "error")
        self.routes = [r for r in data.get("routes", "").split() if r]
        self.proxy_url = data.get("proxy_url", "")
        self.proxy_state = data.get("proxy", "none")
        proxy_line = ""
        if self.proxy_url:
            proxy_line = "\nProxy: %s (%s)" % (self.proxy_url, self.proxy_state)
        else:
            proxy_line = "\nProxy: not set in /etc/corpnet/corpnet.conf"
        self.switch.handler_block_by_func(self.on_switch)
        self.switch.set_active(state in ("on", "partial"))
        self.switch.handler_unblock_by_func(self.on_switch)

        if state == "none":
            self.switch.set_sensitive(False)
            self.info.set_text(
                "No VPN tunnel is on. The company network already works without this switch."
                + proxy_line
            )
        elif state == "error":
            self.switch.set_sensitive(False)
            self.info.set_text("Cannot read the routing state: %s" % data.get("error", ""))
        else:
            self.switch.set_sensitive(True)
            tables = data.get("tables", "").strip()
            text = "VPN table: %s\nLAN: %s\nCompany routes: %s" % (
                tables or "-",
                data.get("lan", "-"),
                data.get("routes", "-"),
            )
            text += proxy_line
            if state == "partial":
                text += "\nMissing: %s" % data.get("missing", "")
            self.info.set_text(text)

    def set_busy(self, busy, message=""):
        self.busy = busy
        self.switch.set_sensitive(not busy)
        self.test_button.set_sensitive(not busy)
        if busy:
            self.result.set_text(message)

    def on_switch(self, switch, _pspec):
        if self.busy:
            return
        want = switch.get_active()
        self.set_busy(True, "Waiting for administrator approval..." if want else "Turning off...")
        threading.Thread(target=self.worker, args=(want,), daemon=True).start()

    def worker(self, want):
        try:
            res = subprocess.run(
                [PKEXEC, HELPER, "on" if want else "off"],
                capture_output=True,
                text=True,
                timeout=180,
            )
            error = "" if res.returncode == 0 else (res.stderr or res.stdout).strip()
        except (OSError, subprocess.SubprocessError) as exc:
            error = str(exc)
        GLib.idle_add(self.done, want, error)

    def done(self, want, error):
        self.set_busy(False, "")
        data = read_status()
        self.routes = [r for r in data.get("routes", "").split() if r]
        self.proxy_url = data.get("proxy_url", "")
        if error:
            self.result.set_text("Not changed: %s" % error.splitlines()[-1])
        elif want:
            if self.proxy_url and gnome_proxy_on(self.proxy_url, self.routes):
                self.result.set_text("Company routes are on. Proxy set for desktop apps.")
            elif self.proxy_url:
                self.result.set_text("Company routes are on. Proxy URL is not valid.")
            else:
                self.result.set_text("Company routes are on. No proxy configured.")
        else:
            gnome_proxy_off()
            self.result.set_text("Company routes are off. Proxy is off.")
        self.refresh()
        return False

    def on_test(self, _button):
        self.set_busy(True, "")
        threading.Thread(target=self.test_worker, daemon=True).start()

    def test_worker(self):
        try:
            out = subprocess.run(
                [HELPER, "test"], capture_output=True, text=True, timeout=30
            ).stdout
        except (OSError, subprocess.SubprocessError) as exc:
            out = "error=%s" % exc
        GLib.idle_add(self.test_done, out)

    def test_done(self, out):
        self.set_busy(False, "")
        parts = {}
        for line in out.splitlines():
            if "=" in line:
                key, _, value = line.partition("=")
                parts[key] = value
        code = parts.get("connect", "")
        text = parts.get("result", parts.get("error", "no answer"))
        if code:
            text += " (HTTP %s)" % code
        self.result.set_text(text)
        return False


def main():
    win = Window()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
