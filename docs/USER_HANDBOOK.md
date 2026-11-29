# کتابچهٔ کاربر 30nA Hybrid CLI

این کتابچه برای `main` پس از ادغام [PR #1](https://github.com/sina1991/30nA-hybrid-CLI/pull/1) است.
قابلیت‌ها بر مبنای تغییرات تا `a5e7ad9` توضیح داده شده‌اند. نصب عملیاتی
ادغام‌شده روی VPS هنوز تأیید نشده و Release عمومی برای این شاخه وجود ندارد.

## ۱. محصول و حدود استفاده

`30na` هم ماژول‌ها، حساب‌ها، Slotها و Workerهای Hybrid را ارائه می‌کند
و هم فرمان‌های مدیریت VPS را اجرا می‌کند. رابط وب همان Dashboard Hybrid
است. در آن، ماژول‌های Monitoring وضعیت Local را نشان می‌دهند و مدیر می‌تواند
تونل پایدار بسازد، Start، Stop، Restart یا Delete کند. افزودن و حذف Host نیز در پنل ارائه می‌شود.
سرویس‌های مجاز و سرویس‌های Telegram را می‌توان از پنل هم کنترل کرد. اجرای دستهٔ ازپیش‌تنظیم‌شدهٔ پروفایل از پنل و آزمون سفارشی از CLI انجام می‌شود. Telegram
در Dashboard گزارش وضعیت دارد و راه‌اندازی آن جداگانه انجام می‌شود.

| کار | رابط |
|---|---|
| ماژول‌ها، Slotها، حساب، Chat، Worker و Demo Trading | Dashboard و فرمان‌های Hybrid |
| Hostها، Tunnelها، Listenerها و وضعیت سرویس‌ها | ماژول‌های Monitoring و CLI |
| ساخت و چرخهٔ عمر تونل پایدار | Managed Tunnels و CLI |
| ثبت و حذف Host، چرخهٔ عمر سرویس‌های مجاز | Dashboard و CLI |
| تست پروفایل Xray و تاریخچه | دستهٔ تنظیم‌شده در Dashboard و فرمان‌های CLI |
| تنظیم Bot و گزارش‌های عملیاتی آن | CLI و چت خصوصی Telegram |

## ۲. نصب آزمایشی

یک VPS تازهٔ Ubuntu 24.04 با systemd، دسترسی root، دامنهٔ اشاره‌کننده به
VPS و TCP 80/443 قابل‌دسترسی برای گواهی دامنه آماده کنید. پیش‌بررسی نصاب
وجود پورت‌ها و منابع لازم را بررسی می‌کند. سرور دارای نصب قبلی Hybrid یا
CLI را برای پذیرش اولیه انتخاب نکنید. مسیر مهاجرت خودکار هنوز آماده نیست.

روی VPS آزمایشی، دامنه و ایمیل نمونه را با مقدارهای خود جایگزین کنید.

```bash
clear
git clone --branch main --single-branch https://github.com/sina1991/30nA-hybrid-CLI.git
cd 30nA-hybrid-CLI
target_revision=$(git rev-parse HEAD) &&
bash install.sh --check-only --ref "$target_revision" --domain dashboard.example.com --email admin@example.com --non-interactive
```

پس از موفقیت پیش‌بررسی، همان Commit و تنظیمات را برای نصب استفاده کنید.

```bash
clear
cd 30nA-hybrid-CLI
target_revision=$(git rev-parse HEAD) &&
bash install.sh --ref "$target_revision" --domain dashboard.example.com --email admin@example.com --non-interactive
```

نصاب آدرس Dashboard را چاپ می‌کند. آدرس معمول `https://dashboard.example.com/`
است. HTTPS عمومی را Nginx و گواهی دامنه فراهم می‌کنند. ورود اولیه از
اعتبارنامهٔ نصب در `/etc/30na/customer-token` شروع می‌شود. آن را فقط روی VPS
خودتان و در نشست SSH مطمئن بخوانید و در صفحهٔ ورود Dashboard وارد کنید.
در بخش حساب‌ها می‌توان حساب مدیریتی اولیه و سپس کاربران جدا ساخت.

```bash
clear
cat /etc/30na/customer-token
```

برای تأیید نسخه و دو خانوادهٔ دستور:

```bash
clear
cat /etc/30na/installed-release
30na --help
30na -help
30na modules list
30na -host -list -ids
```

## ۳. کار روزمره در Dashboard

1. وارد Dashboard شوید و یک Slot استاندارد بسازید.
2. در پیکربندی Slot، بخش **Module** را باز کنید. از دستهٔ **Monitoring** ماژول موردنظر را انتخاب و اجرا کنید.
3. در **Managed Tunnels**، نتیجهٔ تازهٔ اجرا دکمه‌های تونل‌های پایدار و فرم افزودن را نشان می‌دهد. اگر نمایش قدیمی است، ماژول را دوباره اجرا کنید.
4. برای افزودن تونل، جهت، Remote Host ID و دو پورت را وارد کنید. Bind خالی معادل Loopback است. جهت و مقصد را در تأیید نهایی بررسی کنید.
5. برای تغییر تونل موجود، از **Start**، **Stop**، **Restart** یا **Delete** همان ردیف استفاده کنید. مجوز نوشتن در سرور بررسی می‌شود.

| ماژول | چه چیزی می‌بینید |
|---|---|
| Network Listeners | TCP Listener و UDP Bind مشاهده‌شده از دید کاربر Dashboard |
| Managed Hosts | شناسهٔ Local و میزبان‌های ثبت‌شده |
| Managed Tunnels | مبدأ، مقصد، جهت، وضعیت و پایداری |
| System Services | نام Unit و وضعیت Load، Active و Substate |
| Telegram Services | وضعیت Unit ربات و تونل اختصاصی آن |

Inventory تقریباً هر ۳۰ ثانیه منتشر می‌شود. `ok` همراه لیست خالی یعنی
خواندن موفق بوده و موردی پیدا نشده است. `unavailable` یعنی جمع‌آوری یا
خواندن انجام نشده و `stale` یعنی گزارش معتبر بیش از ۱۵۰ ثانیه قدمت دارد.
اگر نتیجهٔ یک عملیات نامعلوم بود، ابتدا Inventory یا CLI را بررسی کنید.

## ۴. Host و Tunnel در ترمینال

همان حساب سیستمی را برای CLI انتخاب کنید که مالک تنظیمات است. Inventory
Dashboard از وضعیت root می‌خواند. در این شاخه `-host -add` اتصال SSH را
تأیید، تنظیم و Host را ثبت می‌کند. نصب Hybrid روی مقصد مرحلهٔ مستقلی است.

```bash
clear
30na -host -list -ids
30na -host -add -domain peer.example.com -onboard
30na -host -list -ids
```

شناسهٔ ۱ Local است. در نمونهٔ زیر فرض شده مقصد واقعی شناسهٔ ۲ دارد،
پورت ۱۹۴۴۳ روی Local آزاد است و مقصد سرویس را روی ۴۴۳ ارائه می‌دهد.

```bash
clear
30na -tunnel -forward -persistent -localhost -remote-id 2 -local-port 19443 -remote-port 443
30na -tunnel -list
30na -tunnel -list -FULL
```

برای Reverse پایدار، از پورت Local آزاد دیگری استفاده کنید. Reverse از
سرور Remote اتصال SSH را آغاز می‌کند و شرایط ورود و Policy آن مسیر را
لازم دارد.

```bash
clear
30na -tunnel -reverse -localhost -remote-id 2 -local-port 19444 -remote-port 443
30na -tunnel -list -json
```

`ready` مرحلهٔ برقراری Forwarding را نشان می‌دهد. برای تأیید سرویس
مقصد، روی Listener با همان پروتکل سرویس آزمون انجام دهید. ID تونل را
از `-FULL` بردارید و در صورت نیاز همراه `-start/-stop/-restart/-delete`
به `30na -tunnel` بدهید. به جای ID تونل، Remote Host ID وارد نکنید.

## ۵. پورت، سرویس، TUI و ماژول‌های Hybrid

```bash
clear
30na -sys -hostname -ip -uptime
30na -port -list
30na -port -list -FULL
30na -port -check 19443 -tcp
30na -service -active
30na -service -status -unit ssh.service
30na -menu -tui
```

`-json` برای فهرست Tunnel و Port دادهٔ ماشینی می‌دهد. برای تغییر وضعیت
سرویس، ابتدا نام دقیق `.service` و اثر آن روی اتصال جاری را ببینید.
برای استفادهٔ روزمره از Hybrid:

```bash
clear
30na modules list
30na modules run network-listeners --input '{"protocol":"tcp"}'
30na modules run ops-tunnels
30na shell
```

| بخش Hybrid | مسیر استفاده |
|---|---|
| Slotها و Workspace | افزودن Slot، اتصال Module، اجرا، ذخیرهٔ Workspace و بازیابی از رابط Dashboard |
| Worker | انتخاب Artifact منتشرشده، تعریف Worker، پیکربندی، Enable، اجرا و مشاهدهٔ Execution History |
| حساب و Chat | ساخت حساب، ورود با کاربر خودش، مدیریت Chat و درخواست اتاق. `30na account --help` و `30na chat --help` |
| اندیکاتور و Signal | ساخت و تنظیم از Dashboard. فرمان‌های `30na indicators --help` و `30na signals --help` |
| Demo Trading | حساب کاغذی، سفارش‌ها و گزارش‌ها. `30na demo --help` |

در Worker، وضعیت `accepted` فقط ثبت درخواست را نشان می‌دهد. نتیجهٔ موفق
بعد از `succeeded` قابل استناد است. پس از Timeout یا قطع مرورگر، ابتدا
Execution History را بررسی کنید.

## ۶. تلگرام و تست پروفایل

تلگرام به توکن BotFather و شناسهٔ عددی مالک نیاز دارد. فایل خصوصی
`/root/bot-config.txt` اولویت دارد و دو فیلد `BOT_TOKEN` و `OWNER_ID` را
از آن می‌خواند. `TUNNEL_PORTS` اختیاری است. توکن را در Git یا Chat ثبت نکنید.
برای کلیدهای ارسالی در گفتگو از BotFather توکن جایگزین بگیرید.

```bash
clear
30na -telegram -install-check
```

تنها روی میزبان انتخاب‌شده به شروع Bot پاسخ مثبت بدهید. نصاب Direct HTTPS
و سپس تونل تنظیم‌شده را تست می‌کند. اگر لازم باشد، Host واسط و تأیید پورت
آزاد را می‌خواهد. Hybrid برای CODE داخلی از ۱۸۴۴۳ استفاده می‌کند، پس
پیشنهاد پورت دیگر در نصب ترکیبی طبیعی است. در چت خصوصی، `/menu`، `/ip`
و `/show` در دسترس‌اند. در `/ip`، خروجی ipify با IP رابط‌های VPS
دو مشاهدهٔ متفاوت هستند.

برای تست لینک‌های پروفایل به Xray آماده و فایل ورودی خصوصی نیاز دارید.
از Help سوییچ‌ها و مسیر فایل‌ها را ببینید و ابتدا گروه کوچک انتخاب کنید.

```bash
clear
30na -test -help
30na -test -lists
```

## ۷. مسیر عیب‌یابی کاربر

| نشانه | نخستین بررسی |
|---|---|
| ورود یا Dashboard باز نمی‌شود | URL دامنه، DNS، وضعیت Nginx و گواهی دامنه |
| Slot نتیجه ندارد | ورود معتبر، مجوز Monitoring و اجرای دوبارهٔ ماژول |
| تونل در وضعیت ready است ولی سرویس باز نمی‌شود | تست واقعی پروتکل مقصد از Listener و بررسی Bind |
| ساخت یا حذف نتیجهٔ نامعلوم داد | تکرار نکنید. ابتدا `30na -tunnel -list -FULL` و وضعیت پورت را بخوانید. |
| Bot جواب نمی‌دهد | وضعیت `30na-telegram.service`، مسیر Bot API و وجود Poller دیگر با همان توکن |
| CLI و Dashboard میزبانی متفاوت نشان می‌دهند | نسخه، کاربر اجراکننده، VPS جاری و زمان ثبت Inventory را مقایسه کنید. |

برای گزارش نقص، نام VPS، Commit نصب‌شده، ساعت رخداد، فرمان یا نام Slot،
خروجی خطا و نتیجهٔ مورد انتظار را بفرستید. اطلاعات ورود و مسیرهای خصوصی
را از گزارش حذف کنید. [کتابچهٔ ایجنت و عیب‌یابی](AGENT_HANDBOOK.md)

### عملیات Host و سرویس در پنل

از Slot **Managed Hosts**، دامنه یا IP مقصد را وارد کنید و Add host
را تأیید کنید. ثبت به دسترسی SSH از قبل آماده با کلید مدیریت نیاز دارد.
اگر Tunnel ثبت‌شده به Host اشاره کند، حذف Host از پنل رد می‌شود.

در **System Services** یا **Telegram Services**، Start، Stop و Restart
برای Unitهایی ارائه می‌شود که سیاست سرور اجازه می‌دهد. دو سرویس Telegram
در سیاست پیش‌فرض هستند. برای سرویس‌های دیگر، root باید نام دقیق Unit را
در `/etc/30na/ops-managed-units` ثبت کند. SSH، Nginx و سرویس‌های اصلی
مدیریت از این رابط قابل تغییر نیستند. بعد از تغییر سیاست، تا Inventory
بعدی صبر کنید و Slot را دوباره اجرا کنید.

### اجرای تست پروفایل از پنل

فایل خصوصی `/root/vless-bench/profiles.txt` و Xray را مثل نسخهٔ CLI
آماده کنید. مدیر سیستم یک تا پنج شمارهٔ پروفایل را با ویرگول در
`/etc/30na/profile-check-ids` ثبت می‌کند. برای مثال مقدار `1,3,5`.
در **Monitoring → Profile Benchmark** روی **Run configured profiles**
بزنید. پذیرفته‌شدن درخواست به معنی پایان تست نیست. بعد از جمع‌آوری بعدی
Inventory، Slot را دوباره اجرا کنید. پنل نتیجهٔ Unit و فقط فیلدهای عددی
و وضعیت منتخب پروفایل‌ها را نشان می‌دهد.

### مسیرهای پشتیبان تلگرام

در **Telegram Services**، **Add relay** را انتخاب کنید و نام Host ثبت‌شده،
پورت محلی آزاد و اولویت را وارد کنید. تونل روی Loopback به Telegram Bot API
می‌رسد. مسیر بعد از بررسی اتصال ثبت می‌شود. ربات مسیرهای پیشین را ترجیح
می‌دهد و هنگام خطای اتصال به مسیرهای پشتیبان، به ترتیب اولویت، می‌رسد.
روی VPS واسط فقط SSH آماده لازم است. همان Poller روی سرور اصلی باقی می‌ماند.
دکمهٔ حذف برای مسیرهای اضافه‌شده از همین رابط در دسترس است.

```bash
clear
30na -telegram -tunnel -show
30na -telegram -tunnel -add -host peer.example.com -local-port 19443 -priority 20
```
