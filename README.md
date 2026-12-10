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

## Requirements

- Linux with NetworkManager and systemd (tested on Ubuntu 24.04, GNOME)
- Python 3 with PyGObject and GTK 3 (`python3-gi`, installed by default on Ubuntu)
- `pkexec` (polkit) for the administrator approval dialog
- A VPN that uses policy routing, as WireGuard and ProtonVPN do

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

A later install keeps an existing `/etc/corpnet/corpnet.conf`.

## Run

Open **Company Net** from the application menu, or:

```bash
corpnet-gui
```

The switch turns the company routes on and off. The first change asks for the
administrator password. The **Test company network** button shows which route an
address uses.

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

- The VPN rebuilds its routing table on every reconnect. Run the switch again
  after a reconnect.
- The helper finds the tunnel table at run time. It does not hardcode a table
  number.
- HTTP and SOCKS proxy settings are not handled by this app.
