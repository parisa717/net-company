# Company Net — راهنمای فارسی

یک اپ کوچک برای لینوکس. با یک کلید، شبکه شرکت را وقتی VPN روشن است وصل نگه می‌دارد.

راهنمای انگلیسی: [README.md](README.md)

## مشکل چیست

VPN تمام‌تونل (مثل ProtonVPN یا WireGuard) همه ترافیک را از تونل می‌فرستد.
سابنت‌های شرکت هم داخل تونل می‌روند و جواب نمی‌دهند. این اپ مسیر سابنت‌های شرکت را
از کارت شبکه شرکت می‌فرستد. بقیه ترافیک روی VPN می‌ماند.

```
سابنت‌های شرکت  ->  کارت شبکه  ->  شبکه شرکت
بقیه ترافیک     ->  VPN        ->  اینترنت
```

## نیازها

- لینوکس با NetworkManager و systemd
- پایتون ۳ با PyGObject و GTK 3
- `pkexec` (polkit) برای پنجره رمز ادمین
- دستور `ip`
- VPN‌ای که از جدول مسیر جدا استفاده می‌کند (WireGuard و ProtonVPN این‌طورند)

دبیان و فدورا هر دو NetworkManager و systemd و polkit دارند. اپ روی هر دو یکی است.
فقط روی اوبونتو ۲۴.۰۴ تست شده.

## دانلود و نصب

### ۱. کد را بگیر

```bash
git clone https://github.com/parisa717/net-company.git
cd net-company
```

اگر `git` نداری: در صفحه گیت‌هاب دکمه **Code** بعد **Download ZIP** را بزن و فایل را باز کن.

### ۲. بسته‌ها را نصب کن

دبیان و اوبونتو:

```bash
sudo apt update
sudo apt install -y python3-gi gir1.2-gtk-3.0 policykit-1 iproute2
```

فدورا:

```bash
sudo dnf install -y python3-gobject gtk3 polkit iproute
```

### ۳. نصب کن

```bash
sudo bash corpnet/install.sh
```

بعد از نصب، **Company Net** در منوی برنامه‌ها هست.

## طرز استفاده

1. اول VPN را وصل کن.
2. برنامه را باز کن: از منوی برنامه‌ها، یا دستور `corpnet-gui`.
3. کلید را روشن کن. رمز ادمین پرسیده می‌شود.
4. دکمه **Test company network** را بزن. باید بنویسد `company network is used` و یک کد HTTP.

کلید بعد از بستن پنجره هم روشن می‌ماند. خواستن تو ذخیره می‌شود و مسیرها بعد از هر
قطع و وصل VPN خودکار برمی‌گردند.

وقتی شبکه شرکت لازم نیست، کلید را خاموش کن. آن وقت همه ترافیک داخل تونل VPN می‌رود
و هیچ چیزی در پس‌زمینه اجرا نمی‌شود.

## آپدیت

```bash
cd net-company
git pull
sudo bash corpnet/install.sh
```

تنظیمات `/etc/corpnet/corpnet.conf` دست‌نخورده می‌ماند.

## حذف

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

## تنظیمات

فایل `/etc/corpnet/corpnet.conf`:

```
ROUTES="172.16.0.0/12 192.168.0.0/16"   # سابنت‌های شرکت
TEST_IP="172.16.110.26"                 # آدرسی که دکمه Test چک می‌کند
PROXY=""                                # اختیاری، پایین را ببین
NO_PROXY_EXTRA=""                       # نام‌هایی که از پروکسی رد شوند
```

اگر VPN خودش از آدرس‌های `10.x` استفاده می‌کند، `10.0.0.0/8` را اضافه نکن.

## پروکسی

اگر پروکسی نداری، `PROXY` را خالی بگذار. اگر داری، آدرس کامل را بنویس:

```
PROXY="http://192.168.128.10:8080"
PROXY="socks5://127.0.0.1:1080"
```

HTTP و HTTPS و SOCKS4 و SOCKS5 قبول است. کلید برنامه پروکسی را در دو جا اعمال می‌کند:

- فایل `/etc/profile.d/99-corpnet-proxy.sh` برای ترمینال‌های جدید
  (`http_proxy` و `https_proxy` و `all_proxy` و `no_proxy`)
- تنظیم پروکسی گنوم برای برنامه‌های گرافیکی

قبل از تغییر، تنظیم‌های گنوم در `~/.config/corpnet/gnome-proxy.snapshot` ذخیره می‌شوند.
وقتی کلید را خاموش کنی، پروکسی خودت برمی‌گردد و فایل پاک می‌شود. دستور
`sudo corpnet-helper off` هم همین کار را می‌کند. پروکسی خودت هیچ‌وقت پاک نمی‌شود.

اگر پروکسی گنوم دیگر همان نباشد که اپ گذاشته بود، اپ مقدار جدید تو را نگه می‌دارد و
فقط فایل snapshot قدیمی را پاک می‌کند.

`no_proxy` همیشه `localhost` و `127.0.0.1` و `::1` و همه سابنت‌های `ROUTES` را دارد.
برای دامنه‌های داخلی از `NO_PROXY_EXTRA` استفاده کن:

```
NO_PROXY_EXTRA=".corp.local,.intra"
```

ترمینالی که از قبل باز بود، محیط قبلی را نگه می‌دارد. یک ترمینال تازه باز کن یا
دستور `. /etc/profile.d/99-corpnet-proxy.sh` را بزن.

## خط فرمان

```bash
sudo corpnet-helper on       # مسیرها را اضافه کن
sudo corpnet-helper off      # مسیرها را بردار
corpnet-helper status        # وضعیت، بدون رمز
corpnet-helper test          # یک آدرس را چک کن
sudo corpnet-helper reapply  # فقط اگر کلید روشن است اعمال کن
```

## کنترل از راه دور

با `corpnet-proton` می‌توانی پروتون را از یک ترمینال دور روشن و خاموش کنی. اپ پروتون
اتصال NetworkManager می‌سازد و اسکریپت آن را با نام پیدا می‌کند.

```bash
ssh you@192.168.128.81
corpnet-proton verify
corpnet-proton status
sudo corpnet-proton on
sudo corpnet-proton off
sudo corpnet-proton restart
```

`verify` به root نیاز ندارد و یک سوال را جواب می‌دهد: تونل بالاست و شبکه شرکت
هست یا نه. جواب سالم این‌طور است:

```
vpn=up conn=corpnet-proton dev=proton0
public_ip=185.100.235.153
company_ip=172.16.110.26 ping=yes via_lan=192.168.128.1
company=reachable
internet=yes
result=ok: tunnel up and company network there
```

`on` اتصال را بالا می‌آورد، تا ۲۵ ثانیه صبر می‌کند تا تونل بیاید، نگهبان را روشن
می‌کند و مسیرهای شرکت را برمی‌گرداند. `off` اتصال را قطع می‌کند و نگهبان را خاموش
می‌کند. `save` همان لحظه یک کپی از پروفایل فعال می‌گیرد.

اپ پروتون وقتی تونل قطع می‌شود پروفایل NetworkManager خودش را پاک می‌کند و پروفایل
را فقط در حافظه نگه می‌دارد، پس فایلی برای کپی نیست. `save` پروفایل را از تونل زنده
می‌سازد: کلید WireGuard و سرور از خود دستگاه خوانده می‌شود، آدرس و DNS از
NetworkManager. نتیجه در `/etc/corpnet/proton-profile.nmconnection` ذخیره می‌شود و
`on` همان را با uuid تازه برمی‌گرداند. اگر کپی نداری، یک بار در اپ پروتون روی خود
سیستم Connect بزن، بعد این را اجرا کن:

```bash
sudo corpnet-proton save
sudo corpnet-proton guard on
```

نگهبان یک تایمر systemd است و هر ۳۰ ثانیه اجرا می‌شود. اگر نگهبان روشن باشد و تونل
خاموش شود، تایمر دوباره اتصال را بالا می‌آورد. پس قطع شدن پروتون ماشین را وسط کار
بی‌وی‌پی‌ان نمی‌گذارد. `off` نگهبان را خاموش می‌کند، پس تایمر دیگر اتصال را برنمی‌گرداند.

`status` هر خط را به شکل `key=value` چاپ می‌کند:

```
proton=on
conn=ProtonVPN NL-FREE#242
dev=proton0
guard=on
killswitch=on
lan=192.168.128.81
ssh=listening (port 22)
corpnet.state=on
```

`profile=` مقدار `saved` یا `missing` می‌دهد.

نکته‌های ssh:

- از شبکه شرکت، ssh با پروتون روشن و خاموش کار می‌کند.
- از اینترنت، جواب بسته‌ها ممکن است از تونل برود. آدرس شبکه شرکت را استفاده کن یا
  پروتون را خاموش کن.
- اگر killswitch پروتون روشن بماند و تونل خاموش باشد، ترافیک بیرون ممکن است قطع شود.
  `status` مقدار `killswitch=` را نشان می‌دهد.

### دسترسی از بیرون شبکه

Tailscale یک آدرس دوم به ماشین می‌دهد که از هر شبکه‌ای کار می‌کند، پس ssh به پورت
فوروارد نیاز ندارد. یک بار روی ماشین نصبش کن:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --accept-dns=false --hostname=hp-corpnet
```

لینکی که چاپ می‌شود را باز کن و وارد شو. بعد Tailscale را روی کامپیوتر دیگر نصب کن
و با همان حساب وارد شو. از آنجا:

```bash
ssh <user>@hp-corpnet
```

اگر نام پیدا نشد، آدرس `100.x.y.z` را از `tailscale ip -4` استفاده کن. Tailscale با
روشن بودن پروتون هم کار می‌کند. اگر killswitch پروتون روشن بماند و تونل خاموش باشد،
ممکن است Tailscale را هم ببندد.

## اگر کار نکرد

| چه می‌بینی | چه کار کن |
| --- | --- |
| کلید خاکستری است و می‌گوید تونل نیست | اول VPN را وصل کن، بعد برنامه را باز کن |
| پنجره رمز نمی‌آید | `corpnet-gui` را از ترمینال اجرا کن و خطا را ببین |
| Test می‌گوید `traffic goes through the VPN tunnel` | `sudo corpnet-helper reapply` بزن و پیام را ببین |
| شبکه شرکت بعد از قطع و وصل قطع است | `systemctl list-timers corpnet.timer` و `journalctl -u corpnet.service -n 20` |
| سابنت‌ها اشتباه است | `ROUTES` را در `/etc/corpnet/corpnet.conf` عوض کن |
| پروکسی در ترمینال اعمال نمی‌شود | ترمینال تازه باز کن، یا `. /etc/profile.d/99-corpnet-proxy.sh` را بزن |
| پیام `Proxy URL is not valid` | `PROXY` را به شکل کامل `scheme://host:port` بنویس |
| بعد از خاموش کردن، پروکسی خودت برگشته | درست است: اپ فایل `~/.config/corpnet/gnome-proxy.snapshot` را برمی‌گرداند |

## محدودیت‌ها

- فایل پروکسی فقط روی ترمینال‌های تازه اثر دارد. ترمینال باز، محیط قبلی را نگه می‌دارد.
- اگر رویداد NetworkManager نیاید، حداکثر ۶۰ ثانیه طول می‌کشد تا تایمر مسیرها را برگرداند.
