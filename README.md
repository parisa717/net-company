# Company Net

A small desktop app for Linux with one switch. It keeps the company network
reachable while a full-tunnel VPN is on.

Persian guide: [README.fa.md](README.fa.md)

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

- Linux with NetworkManager and systemd
- Python 3 with PyGObject and GTK 3
- `pkexec` (polkit) for the administrator approval dialog
- `ip` (iproute)
- A VPN that uses policy routing, as WireGuard and ProtonVPN do

Ubuntu and Fedora both use NetworkManager, systemd and polkit, so the app works
the same way on both. Tested on Ubuntu 24.04 only.

## Install

### 1. Get the code

```bash
git clone https://github.com/parisa717/net-company.git
cd net-company
```

No git? On the GitHub page press **Code** then **Download ZIP**, and unzip it.

### 2. Install the packages

Debian and Ubuntu:

```bash
sudo apt update
sudo apt install -y python3-gi gir1.2-gtk-3.0 policykit-1 iproute2
```

Fedora:

```bash
sudo dnf install -y python3-gobject gtk3 polkit iproute
```

### 3. Run the installer

```bash
sudo bash corpnet/install.sh
```

It installs:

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

## Use

1. Connect the VPN first.
2. Open **Company Net** from the application menu, or run `corpnet-gui`.
3. Turn the switch on. The system asks for the administrator password.
4. Press **Test company network**. A working setup shows `company network is used`
   and an HTTP code.

The switch stays on after you close the window. It saves your wish, so the routes
come back after every VPN reconnect.

Turn the switch off when you do not need the company network. Then all traffic
goes back into the VPN tunnel, and nothing runs in the background.

## Update

```bash
cd net-company
git pull
sudo bash corpnet/install.sh
```

The installer keeps your `/etc/corpnet/corpnet.conf`.

## Uninstall

```bash
sudo systemctl disable --now corpnet.timer corpnet-proton-guard.timer
sudo rm -f /etc/systemd/system/corpnet.timer /etc/systemd/system/corpnet.service
sudo rm -f /etc/systemd/system/corpnet-proton-guard.timer
sudo rm -f /etc/systemd/system/corpnet-proton-guard.service
sudo rm -f /etc/NetworkManager/dispatcher.d/90-corpnet
sudo rm -f /usr/local/bin/corpnet-gui /usr/local/libexec/corpnet-helper
sudo rm -f /usr/local/bin/corpnet-proton
sudo rm -f /usr/share/applications/corpnet.desktop
sudo rm -rf /etc/corpnet /var/lib/corpnet
sudo systemctl daemon-reload
```

## Configure

Edit `/etc/corpnet/corpnet.conf`:

```
ROUTES="172.16.0.0/12 192.168.0.0/16"   # company subnets
TEST_IP="172.16.110.26"                 # address used by Test
PROXY=""                                # optional, see below
NO_PROXY_EXTRA=""                       # extra names that skip the proxy
```

Do not add `10.0.0.0/8` when the VPN itself uses 10.x addresses.

## Proxy

Leave `PROXY` empty if you do not use a proxy. To use one, put the full URL:

```
PROXY="http://192.168.128.10:8080"
PROXY="socks5://127.0.0.1:1080"
```

HTTP, HTTPS, SOCKS4 and SOCKS5 are accepted. The switch applies the proxy in two
places:

- `/etc/profile.d/99-corpnet-proxy.sh` sets `http_proxy`, `https_proxy`,
  `all_proxy` and `no_proxy` for new shells.
- The GNOME proxy settings for desktop apps, set by the app when you turn the
  switch on.

Before the app changes the GNOME settings it saves them to
`~/.config/corpnet/gnome-proxy.snapshot`. When you turn the switch off, it puts
your own proxy back and removes the file. `sudo corpnet-helper off` does the same.
A proxy that you set yourself is never lost.

If the desktop proxy is no longer the one the app set, the app keeps your new
value and only deletes the old snapshot file.

`no_proxy` always contains `localhost`, `127.0.0.1`, `::1` and every subnet from
`ROUTES`. Add domains with `NO_PROXY_EXTRA`:

```
NO_PROXY_EXTRA=".corp.local,.intra"
```

Shells that were open before the change keep the old environment. Open a new
terminal, or run `. /etc/profile.d/99-corpnet-proxy.sh`.

## Command line

```bash
sudo corpnet-helper on      # add company routes
sudo corpnet-helper off     # remove them
corpnet-helper status       # read-only state, no password
corpnet-helper test         # check one address
sudo corpnet-helper reapply # apply only when the switch is on
```

`status` prints `key=value` lines:

```
state=on
lan=192.168.128.1/enp3s0
tables=245447468:proton0
routes=172.16.0.0/12 192.168.0.0/16
missing=
```

## Remote control

`corpnet-proton` starts and stops ProtonVPN from a remote shell. The ProtonVPN
app makes a NetworkManager connection, and the script finds it by name.

```bash
ssh you@192.168.128.81
corpnet-proton verify
corpnet-proton status
sudo corpnet-proton on
sudo corpnet-proton off
sudo corpnet-proton restart
```

`verify` needs no root and answers one question: is the tunnel up and is the
company network there. A good answer looks like this:

```
vpn=up conn=corpnet-proton dev=proton0
public_ip=185.100.235.153
company_ip=172.16.110.26 ping=yes via_lan=192.168.128.1
company=reachable
internet=yes
result=ok: tunnel up and company network there
```

`on` starts the connection, waits up to 25 seconds for the tunnel device, turns
the guard on, and puts the company routes back. `off` stops the connection and
turns the guard off. `save` keeps a copy of the running profile at once.

The ProtonVPN app deletes its NetworkManager profile when the tunnel goes down,
and it keeps the profile in memory only, so no file exists to copy. `save` builds
the profile from the running tunnel instead: the WireGuard key, peer and endpoint
come from the device, the address and DNS come from NetworkManager. It stores the
result in `/etc/corpnet/proton-profile.nmconnection`, and `on` puts that back with
a new uuid. If no copy exists yet, connect once in the ProtonVPN app on the
machine, then run:

```bash
sudo corpnet-proton save
sudo corpnet-proton guard on
```

The guard is a systemd timer that runs every 30 seconds. When the guard is on and
the tunnel is down, it starts the connection again. A drop does not leave the
machine without the VPN while you work from another computer. `off` clears the
guard, so the timer does not start the tunnel again.

`status` prints one `key=value` per line:

```
proton=on
conn=ProtonVPN NL-FREE#242
dev=proton0
guard=on
killswitch=on
lan=192.168.128.81
ssh=listening (port 22)
corpnet.state=on
corpnet.proxy=off
```

`profile=` shows `saved` or `missing`.

Notes for SSH:

- From the company network, SSH works with ProtonVPN on or off.
- From the internet, replies can leave through the VPN tunnel. Use the company
  address, or turn ProtonVPN off.
- If the ProtonVPN killswitch stays on while the tunnel is down, outside traffic
  can stop. `status` shows `killswitch=`.

### Reach it from outside

Tailscale gives the machine a second address that works from any network, so SSH
needs no port forward. Install it once on the machine:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --accept-dns=false --hostname=hp-corpnet
```

Open the link it prints and sign in. Then install Tailscale on the other computer
and sign in with the same account. From there:

```bash
ssh <user>@hp-corpnet
```

Use the `100.x.y.z` address from `tailscale ip -4` if the name does not resolve.
Tailscale keeps working while ProtonVPN is up. A ProtonVPN killswitch that stays
on while the tunnel is down can block Tailscale too.

## Automatic re-apply

The VPN builds a new routing table on every reconnect, so the company routes
disappear. The switch remembers your wish in `/var/lib/corpnet/enabled` and two
things put the routes back:

- `/etc/NetworkManager/dispatcher.d/90-corpnet` runs on `up` and `vpn-up`
  events. It retries for 10 seconds while the tunnel table appears.
- `corpnet.timer` runs `corpnet.service` every 60 seconds as a safety net, for
  the case where the VPN app changes routes without a NetworkManager event.

```bash
systemctl status corpnet.timer
systemctl list-timers corpnet.timer
journalctl -u corpnet.service -n 20
```

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Switch is grey and says no VPN tunnel | Connect the VPN first, then reopen the app |
| Password window does not appear | Run `corpnet-gui` from a terminal and read the error |
| Test says `traffic goes through the VPN tunnel` | Run `sudo corpnet-helper reapply` and look at the message |
| Company network dies after reconnect | `systemctl list-timers corpnet.timer` and `journalctl -u corpnet.service -n 20` |
| Wrong subnets | Edit `ROUTES` in `/etc/corpnet/corpnet.conf` |
| Proxy is not used in a terminal | Open a new terminal, or run `. /etc/profile.d/99-corpnet-proxy.sh` |
| `Proxy URL is not valid` | Use the full form `scheme://host:port` in `PROXY` |
| Your own proxy is back after the switch is off | Expected: the app restores `~/.config/corpnet/gnome-proxy.snapshot` |

## Limits

- The helper finds the tunnel table at run time. It does not hardcode a table
  number.
- A reconnect can leave the company network down for up to 60 seconds when the
  NetworkManager event does not fire.
- The proxy file only reaches new shells. Already open terminals keep their
  old environment.
