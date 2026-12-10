# Company Net

A small desktop app for Linux with one switch. It keeps the company network
reachable while a full-tunnel VPN is on.

## The problem

A full-tunnel VPN (ProtonVPN, WireGuard, OpenVPN) adds a default route in its own
policy-routing table. That table catches company traffic too. So the company
subnets stop answering while the VPN is connected.

This app adds explicit routes for the company subnets into the VPN table. Those
subnets go out the LAN card. All other traffic stays on the VPN.

```
company subnets  ->  LAN card  ->  company network
other traffic    ->  VPN       ->  internet
```

## Quick start

Debian and Ubuntu:

```bash
sudo apt update
sudo apt install -y python3-gi gir1.2-gtk-3.0 policykit-1 iproute2
sudo bash corpnet/install.sh
corpnet-gui
```

Fedora:

```bash
sudo dnf install -y python3-gobject gtk3 polkit iproute
sudo bash corpnet/install.sh
corpnet-gui
```

Then turn the switch on. The company network stays up after every VPN reconnect.
Persian guide: [README.fa.md](README.fa.md).

## Requirements

- Linux with NetworkManager and systemd
- Python 3 with PyGObject and GTK 3
- `pkexec` (polkit) for the administrator approval dialog
- `ip` (iproute) and `restorecon` (optional, Fedora only)
- A VPN that uses policy routing, as WireGuard and ProtonVPN do

Ubuntu or Debian:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 policykit-1 iproute2
```

Fedora:

```bash
sudo dnf install python3-gobject gtk3 polkit iproute
```

Ubuntu and Fedora both use NetworkManager, systemd and polkit, so the app works
the same way on both. Tested on Ubuntu 24.04 only.

## Install

```bash
sudo bash corpnet/install.sh
```

This installs:

| File | Path |
| --- | --- |
| GUI | `/usr/local/bin/corpnet-gui` |
| Helper | `/usr/local/libexec/corpnet-helper` |
| Config | `/etc/corpnet/corpnet.conf` |
| Menu entry | `/usr/share/applications/corpnet.desktop` |
| Reconnect hook | `/etc/NetworkManager/dispatcher.d/90-corpnet` |
| Timer | `/etc/systemd/system/corpnet.timer` |

A later install keeps an existing `/etc/corpnet/corpnet.conf`. On Fedora the
installer also relabels the two files with `restorecon`, so SELinux lets the GUI
run the helper.

## Run

Open **Company Net** from the application menu, or:

```bash
corpnet-gui
```

The switch turns the company routes on and off. The first change asks for the
administrator password. The **Test company network** button shows which route an
address uses.

## Automatic re-apply

The VPN builds a new routing table on every reconnect, so the company routes
disappear. The switch remembers your wish in `/var/lib/corpnet/enabled` and two
things put the routes back:

- `/etc/NetworkManager/dispatcher.d/90-corpnet` runs on `up` and `vpn-up`
  events. It retries for 10 seconds while the tunnel table appears.
- `corpnet.timer` runs `corpnet.service` every 60 seconds as a safety net, for
the case where the VPN app changes routes without a NetworkManager event.

Both call `corpnet-helper reapply`. That command does nothing when the switch is
off. Nothing runs in the background when the switch is off.

```bash
systemctl status corpnet.timer    # check the timer
systemctl list-timers corpnet.timer
journalctl -u corpnet.service -n 20
```

## Configure

Edit `/etc/corpnet/corpnet.conf`:

```bash
ROUTES="172.16.0.0/12 192.168.0.0/16"   # company subnets
TEST_IP="172.16.110.26"                 # address used by Test
```

Do not add `10.0.0.0/8` when the VPN itself uses 10.x addresses.

## Command line

```bash
sudo corpnet-helper on      # add company routes
sudo corpnet-helper off     # remove them
corpnet-helper status       # read-only state
corpnet-helper test         # check one address
```

`status` prints `key=value` lines such as:

```
state=on
lan=192.168.128.1/enp3s0
tables=245447468:proton0
routes=172.16.0.0/12 192.168.0.0/16
missing=
```

## Limits

- The helper finds the tunnel table at run time. It does not hardcode a table
  number.
- A reconnect can leave the company network down for up to 60 seconds when the
  NetworkManager event does not fire.
- HTTP and SOCKS proxy settings are not handled by this app.
