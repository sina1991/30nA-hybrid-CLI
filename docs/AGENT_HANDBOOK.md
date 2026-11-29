# کتابچهٔ ایجنت، عیب‌یابی و توسعهٔ 30nA Hybrid CLI

این کتابچه نقطهٔ ورود مستقل برای مأموریت‌های توسعه و رفع نقص است. برای
درک معماری و تشخیص مسیر تغییر، مرور کامل مخزن یا فایل‌های سرور لازم نیست.
برای پیاده‌سازی، فقط فایل هدف و تست همان قرارداد را از جدول پیدا کنید.
وضعیت محیط زنده و Commit بعدی را هنگام پذیرش با شواهد همان اجرا بسنجید.

## ۱. مبنا و قرارداد تحویل

- مخزن `sina1991/30nA-hybrid-CLI` است. تغییر جدید را از `main` به‌روز شروع کنید. `integration/native-core` شاخهٔ تاریخی PR ادغام است.
- مبنای Hybrid برابر `00cea196d4ee162dbcb8b6ebde4fb35de32aa8b6` و مبنای
  CLI برابر `1b7154a7ba1d4594cd4431fb93a0a7bac6e406c9` است. هر دو سورس
  مستقیم‌اند. نسخهٔ `v0.1.0-rc.1` طرح نصب مشترک سابق، مبنای این محصول نیست.
- شواهد اجرای کامل برای Commit عملیاتی `a5e7ad9` در [CI PR](https://github.com/sina1991/30nA-hybrid-CLI/actions/runs/46323579682)
  ثبت شده است. CI شامل Hybrid با Docker و Chromium و تست‌های منتخب CLI بود.
  تست نصب زندهٔ کل محصول و عملیات نوشتن روی VPS انجام نشده است.
- `VERSION` فعلی متعلق به خط Hybrid واردشده است. Release جدید محصول وقتی
  معتبر است که روی مخزن مقصد ساخته شده و به Commit پذیرش‌شده اشاره کند.
- در شروع مأموریت GitHub، شاخه، Base، Head، CI و وضعیت PR را ثبت کنید.
  در گزارش نهایی تعداد Pass، Fail، Skip و آزمون زنده را دقیق بنویسید.

## ۲. نقشهٔ اجرا و مالکیت

```mermaid
flowchart TD
    C["30na CLI"] --> R["Registry ماژول‌های Hybrid"]
    D["Dashboard"] --> B["BFF احرازشده"]
    B --> R
    B --> W["Worker Manager"]
    W --> E["Worker Runtime"]
    E --> S["Docker Sandbox"]
    E --> A["Code Manager Artifact API"]
    A --> M["Data Manager"]
    R --> I["Inventory خواندنی VPS"]
    B --> O["Unix socket عملیات تونل"]
    O --> T["موتورهای Tunnel Agent"]
    C --> T
```

- **ماژول trusted** در Registry و allowlist داخلی ثبت می‌شود و
  `run(data: dict)` دارد. این مسیر برای قابلیت داخلیِ بازبینی‌شده است.
- **Worker کاربر** از Artifact منتشرشده اجرا می‌شود. تعریف شامل
  `worker_id / artifact_id / artifact_hash / entrypoint` است و تابع Worker
  `run(input_payload, configuration)` را می‌گیرد. Sandbox بخشی از قرارداد اجرای HTTP است.
- **VPS Ops** در `thirtyna/` است. CLI با `SWITCH / NAME / run(argv)` Agentها
  را کشف می‌کند. Dashboard اجرای مدیریتی را از مسیرهای صریح BFF و رابط
  محلی محدود انجام می‌دهد.
- **Telegram** Poller محلی با توکن و شناسهٔ مالک خودش است. منوی آن هنوز
  به رجیستری عملیات نوشتنی Dashboard وصل نیست.
- **Host state** متعلق به کاربر سیستم است. Dashboard زیر User/Group
  `30na` اجرا می‌شود و Inventory وضعیت CLI کاربر root را از فایل
  محدود می‌خواند. CLI با کاربر دیگر ممکن است فهرست دیگری بخواند.

## ۳. نقشهٔ تغییر و تست هدف

| مأموریت | محل شروع و قرارداد | آزمون |
|---|---|---|
| افزودن ماژول داخلی | `modules/<id>/manifest.json`، `modules/registry.py:load_modules` و `modules/execution.py:MODULE_FILES/run_module` | `tests/test_unified_ops.py` و suite Dashboard |
| دسترسی، Account و Session | `modules/accounts.py`، `dashboard/upstreams.py:create_router/owner/admin_identity` | `tests/test_accounts_chat.py`، `tests/test_account_chat_api.py` |
| UI، Slot و نمایش نتیجه | `units/consumers/dashboard-core/dashboard/app.py`، `upstream_panel.py` و `modules/slots.py` | suite Dashboard و `browser-tests/check.cjs` |
| Inventory VPS | `modules/ops_snapshot.py:collect/read_section`، پنج ماژول Monitoring مرتبط و `deployment/systemd/30na-ops-inventory.*` | `tests/test_unified_ops.py` و تست زندهٔ Unit |
| نوشتن Tunnel | `modules/ops_control.py:serve/creation_arguments/tunnel_action`، `upstreams.py` و `30na-ops-control.socket` | تست socket peer، سوییچ‌های CLI، BFF و پذیرش زنده |
| Host/SSH و Tunnel | `thirtyna/agents/host.py`، `thirtyna/onboarding.py`، `thirtyna/runtime/{host,service,tunnel}.py`، `persistent_forward.py` و `two_vps.py` در `thirtyna/` | `tests_ops/test_onboarding.py`، `test_tunnel.py`، `test_tunnel_real.py` |
| Port و نمایش گزارش | `thirtyna/agents/port.py:listener_records` و `thirtyna/report.py` | `tests_ops/test_port.py`، `test_report.py` |
| تلگرام و آزمون پروفایل | `thirtyna/agents/telegram.py`، `telegram_menu.py`، `agents/test.py` و `test_history.py` در `thirtyna/` | `tests_ops/test_telegram*.py` و تست تاریخچه و Xray |
| Model/API و SQLite DATA | `units/data-manager/{validation,services,storage}.py` و `api/__init__.py` | `units/data-manager/tests/` |
| ثبت، Build و Publication | `units/code-manager/code_manager/{source_registration,source_archive,build_pipeline,published_artifacts}.py` | suite CODE و Docker E2E |
| Worker، صف و Idempotency | `units/worker-manager/worker_manager/{service,control_service,sqlite_store,api}.py` | suite Manager و `test_control_api.py` |
| Runtime، Artifact و Sandbox | `units/worker-runtime/worker_runtime/{runtime,docker_sandbox,code_manager_adapter,sqlite_store}.py` | Runtime، Docker E2E و `test_history_reuse.py` |
| نصب، TLS، systemd | `install.sh`، `scripts/deployment/provision.py` و `deployment/systemd/` | installer tests و نصب روی VPS تازه |

در جدول، `dashboard/` وقتی مسیر کامل ندارد مخفف
`units/consumers/dashboard-core/dashboard/` است. برای نمادها و مدل‌های
دیگر Hybrid از [مرجع فنی موجود](AGENT_GUIDE.md) استفاده کنید. آن مرجع از
سورس Hybrid وارد شده و این کتابچه وضعیت جدیدِ مسیرهای ادغام را تعیین می‌کند.

## ۴. قراردادهای دقیق Inventory و کنترل

### Inventory

سرویس oneshot `30na-ops-inventory.service` با گروه `30na` اجرا می‌شود.
Timer در Boot و در ادامه تقریباً هر ۳۰ ثانیه آن را صدا می‌زند. خروجی
`/run/30na-ops/inventory.json` با بازنویسی اتمیک و mode `0640`
منتشر می‌شود. دایرکتوری mode `0750` دارد و پس از reboot دوباره ایجاد می‌شود.

```json
{
  "collected_at": 1700000000,
  "sections": {
    "hosts": {"status": "ok", "rows": [{"id": 1, "kind": "LOCAL", "name": "vps", "addresses": ["127.0.0.1"]}]},
    "tunnels": {"status": "unavailable", "rows": []},
    "services": {"status": "ok", "rows": []},
    "telegram": {"status": "ok", "rows": []}
  }
}
```

Web registry IDها `ops-hosts`، `ops-tunnels`، `ops-services`،
`ops-telegram` و `network-listeners` هستند. چهار مورد اول دادهٔ snapshot
با `status / collected_at / rows` می‌دهند. سن بیش از ۱۵۰ ثانیه یا زمان
آینده، `stale` است. خطای collector یک بخش، سایر بخش‌ها را از کار نمی‌اندازد.
`network-listeners` مستقیم از Port Agent می‌خواند و `{"listeners":[...]}`
می‌دهد. ورودی اختیاری `protocol` فقط `tcp` یا `udp` است.

رجیستری دسترسی ماژول‌های Monitoring را از
`THIRTYNA_MONITOR_OWNERS` با پیش‌فرض `customer` کنترل می‌کند.
داشتن نقش Admin و مجوز خواندن Monitor دو بررسی مستقل‌اند. اطلاعات
Monitor به API عمومی بدون ورود اضافه نشود. هیچ توکن، رمز، لاگ سرویس یا
مسیر کلید خصوصی به snapshot اضافه نشود.

### کنترل Tunnel

| API | ورودی و نتیجه |
|---|---|
| `POST /api/upstreams/operations/tunnels` | نقش Admin. `mode` برابر `forward/reverse`، `remote_id` عدد صحیح ۲ به بالا، `local_port/remote_port` عدد صحیح ۱–۶۵۵۳۵ و `bind` اختیاری IPv4. موفقیت HTTP 201. |
| `POST /api/upstreams/operations/tunnels/{id}/{action}` | نقش Admin. ID برابر ۲۴ رقم hex کوچک و `action` یکی از `start/stop/restart/delete`. فقط تونل پایدار. موفقیت HTTP 200. |

شناسهٔ مسیر از UI تعیین می‌شود، هویت از نشست احرازشدهٔ Hybrid. موفقیت
`payload.status=applied` است. ورودی نامعتبر 422، شناسهٔ تونل پایدار
یافت‌نشده 404 و نتیجهٔ نامعلوم 503 می‌گیرد. خطای احراز هویت تابع قرارداد
BFF است. در `503` هیچ Retry خودکار انجام نشود.

`30na-ops-control.socket` با mode `0660` و گروه `30na` روی
`/run/30na-ops-control.sock` گوش می‌دهد، اتصال را به
`30na-ops-control@.service` تحویل می‌دهد و هم‌زمان یک اتصال می‌پذیرد.
سرویس UID را با `SO_PEERCRED` می‌گیرد و فقط UID کاربر Dashboard را
قبول می‌کند. پیام JSON یک‌خطی حداکثر ۱۰۲۴ بایت است.
Lifecycle به `persistent_forward.operate` یا `two_vps.operate` می‌رسد.
ساخت با آرگومان‌های ثابت به همان `30na -tunnel` می‌رسد. Bind خالی
Loopback، Forward جدید persistent و Reverse جدید از موتور دو VPS است.
فرمان Shell عمومی، رشتهٔ آرگومان دلخواه و اجرای فایل ورودی مجاز نیست.

## ۵. داده، فرایند، TLS و مسیرهای مهم

| مسیر | مالک و کاربرد |
|---|---|
| `/opt/30na/releases/<sha>`، `/opt/30na/current` | سورس Deploy و لینک نسخهٔ Hybrid؛ Launcher نصب‌شده ممکن است از `dashboard-current` نیز استفاده کند |
| `/etc/30na/installed-release`، `/etc/30na/installer.json` | نسخهٔ تأییدشدهٔ نصب و تنظیمات راه‌اندازی |
| `/etc/30na/customer-token` و `/etc/30na/ca/` | اعتبارنامهٔ خصوصی و CA داخلی. محتوای secret در گزارش قرار نگیرد. |
| `/var/lib/30na/dashboard` | حساب، Slot و state متعلق به Dashboard |
| `${XDG_DATA_HOME:-$HOME/.local/share}/30na` | state عملیاتی CLI هر حساب، از جمله `hosts.db` و state Tunnel |
| `/run/30na-ops/inventory.json` و `/run/30na-ops-control.sock` | مرز خواندن و نوشتن Dashboard برای VPS Ops |
| `/root/bot-config.txt` | فایل خصوصی تنظیمات تلگرام در حالت اجرای root |
| `${XDG_STATE_HOME:-$HOME/.local/state}/30na/tests/history.sqlite` | تاریخچهٔ تست پروفایل CLI |

Hybrid روی localhost مسیرهای داخلی TLS به CODE، Manager، Runtime و
Dashboard را به ترتیب روی ۱۸۴۴۳، ۱۸۴۴۴، ۱۸۴۴۵ و ۱۸۴۴۶ دارد. پورت‌های
برنامهٔ داخلی ۸۰۹۹، ۸۱۰۱، ۸۱۰۲ و ۸۰۲۰ هستند. HTTPS عمومی Dashboard
با دامنه و Nginx روی ۴۴۳ است. نصب این شاخه وب مستقل `-web` را فعال
نمی‌کند. Telegram می‌تواند در صورت برخورد با ۱۸۴۴۳، پورت Loopback دیگری
داشته باشد.

Worker Sandbox را در HTTP حفظ کنید. Artifact باید immutable و SHA-256
برابر بایت‌های خروجی منتشرشده باشد. `accepted`، `running` و
`succeeded` را جدا نگه دارید. در نتیجهٔ نامعلوم، از history یا همان
Idempotency Key برای مشاهده استفاده کنید. وضعیت owner را از payload
کاربر جایگزین هویت معتبر نکنید. منابع cross-owner را از طریق API افشا نکنید.

## ۶. Runbook عیب‌یابی

ابتدا نسخه، میزبان و سرویس‌ها را با فرمان خواندنی ثبت کنید.

```bash
clear
cat /etc/30na/installed-release
systemctl status 30na-dashboard 30na-ops-inventory.timer 30na-ops-control.socket --no-pager
journalctl -u 30na-ops-inventory.service -n 40 --no-pager
```

| نشانه | مسیر تشخیص و رفع |
|---|---|
| Dashboard بالا نیست | DNS و گواهی دامنه را بررسی کنید. `nginx -t`، وضعیت Nginx و لاگ Unit Dashboard را ببینید. قبل از Restart علت را ثبت کنید. |
| Inventory خارج از دسترس یا stale | Timer، آخرین اجرای Collector، مالکیت و mtime فایل `/run/30na-ops/inventory.json` را بررسی کنید. موقتاً `systemctl start 30na-ops-inventory.service` را اجرا کنید و دوباره Monitor را Run کنید. |
| فقط Host یا Tunnel خالی است | خروجی CLI با همان User و VPS مربوط را بخوانید. تفاوت root و کاربر عادی را بررسی کنید. میان `ok` با فهرست خالی و `unavailable` فرق بگذارید. |
| 403 در Monitoring | owner نشست و مقدار مجاز `THIRTYNA_MONITOR_OWNERS` را بررسی کنید. نقش Admin به‌تنهایی به معنی مجوز Monitoring نیست. |
| 403 در عملیات | اعتبار نشست و نقش Admin را بررسی کنید. آزمون را با حساب مدیر معتبر تکرار کنید. |
| 404 در Lifecycle | با `-FULL` شناسه و پایداری را بررسی کنید. Tunnel ID با Host ID یکی نیست. |
| 503 یا قطع شدن درخواست نوشتن | وضعیت تونل و Unit لاگ را بررسی کنید. ممکن است اثر ایجاد شده باشد. از تکرار خودکار اجتناب کنید. |
| SSH timeout یا Host Key failure | اتصال از همان VPS و با همان کلید مدیریت را با مقصد تأییدشده آزمایش کنید. بررسی Host Key را خاموش نکنید. |
| Port collision | `30na -port -check PORT -tcp` را بخوانید و پورت دیگری انتخاب کنید. Listener خارجی را به‌عنوان منبع متعلق به 30na حذف نکنید. |
| Telegram 401/409 | 401 اعتبار توکن و 409 Poller دوم یا تداخل Bot API را بررسی کنید. توکن را در لاگ چاپ نکنید. |
| اجرای Worker ناموفق | ابتدا state terminal و error code را از History بگیرید. Console، Runtime و CODE را با همان Execution ID و Artifact Hash مقایسه کنید. در Timeout یا Restart اجرای قبلی را نامعلوم فرض کنید تا وضعیت مشخص شود. |

برای بررسی شبکه و عملیات تونل:

```bash
clear
30na -host -list -ids
30na -tunnel -list -FULL
30na -port -list -FULL
journalctl -u '30na-ops-control@*.service' -n 40 --no-pager
```

Rollback داده را فقط روی Backup معتبر و با آزمون restore انجام دهید.
مهاجرت خودکار از VPSهای قدیمی پیاده نشده است. مسیرهای پایگاه داده، سرویس و
گواهی را تا زمان مشخص شدن طرح بازگشت دستی بازنویسی نکنید.

## ۷. روند توسعه و پذیرش

1. قرارداد و فیلدهای خروجی را مشخص کنید. رفتار قدیمی CLI، ownership و exit
   code را در تست هدف پوشش دهید.
2. منطق را در عملیات مشترک طراحی کنید. CLI، BFF و Telegram باید از نوع‌های
   ورودی و وضعیت‌های مشترک استفاده کنند. برای نوشتهٔ دارای دسترسی بالا،
   عملیات به allowlist و تأیید هویت محدود بماند.
3. Fixture ایزوله، خطای اعتبارسنجی، خطای backend، Timeout و موفقیت را تست کنید.
   برای تغییر BFF و UI، نشست بدون Admin و رفتار Refresh را هم بررسی کنید.
4. CI روی Head دقیق اجرا شود. سپس روی VPS تازه با دادهٔ آزمایشی، ابتدا
   نصب و ورود، بعد Inventory، سپس ساخت، Stop، Start و حذف یک تونل آزمایشی
   و همخوانی CLI و پنل را بررسی کنید. Reboot و بازیابی را جدا ثبت کنید.
5. هنگام پذیرش، Base/Head، فرمان‌ها، شمار تست‌ها، یافته‌های باز و نتیجهٔ
   VPS را گزارش کنید. Merge و ساخت نسخه بعد از برآورده شدن معیارهای پروژه است.

تست‌های مستقل ادغام و CLI:

```bash
clear
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
.venv/bin/python -m pytest -q tests/test_unified_ops.py
.venv/bin/python -m unittest discover -s tests_ops -p test_report.py
.venv/bin/python -m unittest discover -s tests_ops -p test_port.py
.venv/bin/python -m unittest discover -s tests_ops -p 'test_telegram*.py'
```

تست کامل Hybrid در محیط مجاز Docker و Chromium:

```bash
clear
npm ci --prefix units/consumers/dashboard-core/browser-tests --ignore-scripts --no-audit --no-fund
docker build -t worker-runtime-sandbox-test -f units/worker-runtime/tests/sandbox-image/Dockerfile .
sandbox_image=$(docker image inspect --format '{{.Id}}' worker-runtime-sandbox-test) &&
.venv/bin/python scripts/testing/run_ci.py --image "$sandbox_image" --evidence-dir /tmp/30na-native-ci
```

مسیر `.github/workflows/native-ci.yml` اجرای CI فعلی را تعریف می‌کند.
`--unit-only` عمداً بخش‌هایی از آزمون زندهٔ Docker و مرورگر را حذف می‌کند.
تست سرتاسری CLI و VPS در ادغام جدید هنوز پذیرش مستقل می‌خواهند.

## ۸. کارهای باز و ترتیب ادامه

1. افزودن و حذف Host در Dashboard با قرارداد روشن برای حذف Host وابسته به Tunnel.
2. عملیات Systemd در Dashboard با عملیات محدود و مجوز مناسب و آزمون اثر روی سرویس مدیریت.
3. اتصال Telegram به همان عملیات مشترک و ثبت پایدار چند مسیر Failover.
4. نمایش و کنترل اجرای تست پروفایل از بستر Hybrid با بسته‌بندی محرمانهٔ ورودی و ثبت نتیجه.
5. مهاجرت داده و آزمون Rollback، پذیرش زندهٔ همهٔ عملیات، سپس Release.

مرجع کاربر [کتابچهٔ کاربر](USER_HANDBOOK.md) و مرجع وضعیت
[وضعیت ادغام](UNIFICATION_STATUS.md) است.

### کنترل Host و سرویس

`POST /api/upstreams/operations/manage/{action}` به Admin محدود است.
`host-add` و `host-remove` شیء `{"address":"peer.example.com"}` می‌گیرند.
`service-start`، `service-stop` و `service-restart` فیلد `unit` می‌گیرند.
کنترلر root قبل از Host removal وابستگی Tunnel را بررسی می‌کند و با
`409` آن را رد می‌کند. Unitهای Telegram در allowlist پیش‌فرض‌اند.
فهرست تکمیلی در فایل root-managed `/etc/30na/ops-managed-units` است.
denylist زیرساخت اصلی در کنترلر بر allowlist اولویت دارد. رد سیاست
`403` و نتیجهٔ نامعلوم `503` است. Dashboard مالک فایل سیاست نیست.

### Profile Benchmark

`profile-run` از endpoint مدیریتی مشترک فقط `{}` می‌پذیرد.
`/etc/30na/profile-check-ids` یک تا پنج ID یکتا دارد.
`30na-profile-check.service` با `systemctl start --no-block` صف می‌شود.
HTTP 202 صرفاً تأیید صف است. فایل گزارش خصوصی در
`/var/lib/30na-profile-check/last-result.json` با ثبت اتمیک نگهداری
می‌شود. Collector آن را به `ops-profiles` می‌دهد. هر پروفایل یک اجرا با
۱٬۰۰۰٬۰۰۰ بایت و Timeout محدود دارد. نام، مقصد و لینک در نتیجهٔ پنل
قرار نمی‌گیرند. تست `test_unified_ops.py` سیاست و redaction را می‌سنجد.

### مسیرهای پشتیبان Telegram

رجیستری مسیرها در `/etc/30na/telegram-routes` نگهداری می‌شود.
`modules/ops_telegram_routes.py` مالک ایجاد و حذف Unit اختصاصی هر پورت است.
در `operations/manage`، عملیات `telegram-route-add` ورودی
`host / port / priority` و `telegram-route-remove` فقط `port` می‌گیرد.
Host باید در CLI ثبت‌شده باشد. اضافه‌شدن مسیر نیازمند Probe موفق به Telegram
از Listener جدید است. Poller در هر دور فهرست را می‌خواند. در خطای ارتباطی،
route بعدی را امتحان می‌کند. خطاهای 401، 404 و 409 به مسیر بعدی منتقل نمی‌شوند.
