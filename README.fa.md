# Company Net — راهنمای فارسی

یک اپ کوچک برای لینوکس. با یک کلید، شبکه شرکت را وقتی VPN روشن است وصل نگه می‌دارد.

## مشکل چیست

VPN تمام‌تونل (مثل ProtonVPN یا WireGuard) همه ترافیک را از تونل می‌فرستد.
سابنت‌های شرکت هم داخل تونل می‌روند و جواب نمی‌دهند. این اپ مسیر سابنت‌های شرکت را
از کارت شبکه شرکت می‌فرستد. بقیه ترافیک روی VPN می‌ماند.

## نصب — دبیان و اوبونتو

```bash
sudo apt update
sudo apt install -y python3-gi gir1.2-gtk-3.0 policykit-1 iproute2
sudo bash corpnet/install.sh
corpnet-gui
```

## نصب — فدورا

```bash
sudo dnf install -y python3-gobject gtk3 polkit iproute
sudo bash corpnet/install.sh
corpnet-gui
```

بعد از نصب، **Company Net** در منوی برنامه‌ها هم هست.

## استفاده

1. اول VPN را وصل کن.
2. برنامه را باز کن.
3. کلید را روشن کن. رمز ادمین پرسیده می‌شود.
4. دکمه **Test company network** را بزن. باید بنویسد `company network is used`.

کلید را یک بار روشن کن، کافی است. بعد از هر قطع و وصل VPN، مسیرها خودکار برمی‌گردند.

## تنظیمات

فایل `/etc/corpnet/corpnet.conf`:

```
ROUTES="172.16.0.0/12 192.168.0.0/16"   # سابنت‌های شرکت
TEST_IP="172.16.110.26"                 # آدرسی که دکمه Test چک می‌کند
```

اگر VPN خودش از آدرس‌های `10.x` استفاده می‌کند، `10.0.0.0/8` را اضافه نکن.

## خط فرمان

```bash
sudo corpnet-helper on      # مسیرها را اضافه کن
sudo corpnet-helper off     # مسیرها را بردار
corpnet-helper status       # وضعیت (بدون رمز)
corpnet-helper test         # یک آدرس را چک کن
```

## اگر قطع شد

- وضعیت را ببین: `corpnet-helper status`
- تایمر را ببین: `systemctl list-timers corpnet.timer`
- خطاها: `journalctl -u corpnet.service -n 20`

## محدودیت‌ها

- تنظیم پروکسی HTTP یا SOCKS در این اپ نیست.
- اگر رویداد NetworkManager نیاید، حداکثر ۶۰ ثانیه طول می‌کشد تا تایمر مسیرها را برگرداند.
