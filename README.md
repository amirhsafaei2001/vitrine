# ویترین (Vitrine): رزومه آنلاین و نمونه‌کار حرفه‌ای روی GitHub Pages

**ویترین یک رزومه‌ساز رایگان و متن‌باز است.** دستاوردها، مهارت‌ها و سوابق حرفه‌ای‌تان را در یک پنل ساده روی کامپیوتر خودتان وارد می‌کنید و پیش‌نمایش را می‌بینید. بعد از تأیید شما، رزومه آنلاین‌تان روی GitHub Pages حساب خودتان منتشر می‌شود. کدنویسی، سرور و هزینه لازم نیست.

**نسخهٔ آنلاین:** https://amirhsafaei2001.github.io/vitrine/

![صفحهٔ نمونهٔ ویترین در حالت روشن](docs/screenshots/site-light.png)

*Vitrine is a free, open-source online resume and portfolio builder: write your achievements in a local panel, preview them, and publish a fast personal portfolio website to your own GitHub Pages. [English summary ↓](#english)*

---

## فهرست

- [امکانات](#امکانات)
- [تصاویر](#تصاویر)
- [شروع سریع (برای همه)](#شروع-سریع-برای-همه)
- [افزودن، ویرایش و حذف دستاوردها](#افزودن-ویرایش-و-حذف-دستاوردها)
- [انتشار روی GitHub Pages](#انتشار-روی-github-pages)
- [استفاده با ایجنت‌های هوش مصنوعی (MCP و Skill)](#استفاده-با-ایجنتهای-هوش-مصنوعی-mcp-و-skill)
- [ساختار داده](#ساختار-داده)
- [ساختار فایل‌ها](#ساختار-فایلها)
- [حریم خصوصی و امنیت](#حریم-خصوصی-و-امنیت)
- [رفع مشکلات رایج](#رفع-مشکلات-رایج)
- [برای توسعه‌دهندگان](#برای-توسعهدهندگان)
- [مجوز](#مجوز)

## امکانات

**ساخت رزومه بدون کدنویسی**
- پنل فارسی روی کامپیوتر خودتان، با فرم برای پروفایل و دستاوردها و پیش‌نمایش زندهٔ موبایل، تبلت و دسکتاپ.
- عکس پروفایل که در همان مرورگر به‌شکل مربع برش داده و کوچک می‌شود تا سایت سریع بماند.
- زبان سایت فارسی (راست‌به‌چپ) یا انگلیسی.

**یک سایت حرفه‌ای و سریع**
- دستاوردهای ویژه بالای صفحه نمایش داده می‌شوند و بقیه به‌ترتیب زمان، هر سال در یک طبقه، از جدید به قدیم.
- هر دستاورد عنوان، تاریخ، توضیحات، دسته‌بندی، تگ‌ها، لینک‌ها و سطح حرفه‌ای (کارآموز، جونیور، میدلول، سنیور) دارد. همه‌چیز جز عنوان اختیاری است.
- فیلتر بر اساس دسته‌بندی و جست‌وجو در عنوان، توضیحات و تگ‌ها.
- حالت روشن و تاریک با یک دکمه. انتخاب بازدیدکننده ذخیره می‌شود و پیش‌فرض، تنظیم سیستم اوست.
- تاریخ‌ها با رقم و نام ماه فارسی نمایش داده می‌شوند و فونت Vazirmatn همراه سایت است.
- سایت روی موبایل خوب نمایش داده می‌شود، با کیبورد کار می‌کند و برای چاپ هم مناسب است. بدون JavaScript هم همهٔ محتوا دیده می‌شود.
- حجم کل سایت حدود ۱۵۰ کیلوبایت است و هیچ اسکریپت، فونت یا سرویس خارجی ندارد.

**کار با ایجنت‌های هوش مصنوعی**
- سرور **MCP** بدون وابستگی: Claude، Cursor، VS Code و هر ایجنت سازگار با MCP می‌توانند پروفایل و دستاوردها را بخوانند، اضافه و ویرایش کنند و سایت را بسازند.
- **Skill** آماده (`skills/vitrine/SKILL.md`) که به ایجنت یاد می‌دهد داده را درست و بدون اطلاعات حساس بنویسد.
- انتشار عمداً در اختیار ایجنت نیست؛ همیشه خودتان در پنل پیش‌نمایش را می‌بینید و تأیید می‌کنید.

**دیده‌شدن در گوگل (SEO)**
- عنوان و توضیحات متا، آدرس canonical و تگ‌های Open Graph برای اشتراک در شبکه‌های اجتماعی.
- داده‌های ساختاریافتهٔ Schema.org از نوع `ProfilePage` و `Person`، شامل عنوان شغلی، لینک‌ها و مهارت‌ها.
- ساخت خودکار `sitemap.xml` و `robots.txt` و استفاده از HTML معنایی.

**انتشار ساده و امن**
- انتشار با یک دکمه در حساب GitHub خودتان، بدون نصب Git.
- همیشه اول پیش‌نمایش نشان داده می‌شود و هر انتشار به تأیید فهرست دقیق فایل‌ها نیاز دارد.
- اطلاعات شخصی و توکن شما هرگز وارد مخزن ابزار نمی‌شوند.

## تصاویر

| حالت تاریک | موبایل |
|---|---|
| ![صفحهٔ نمونه در حالت تاریک](docs/screenshots/site-dark.png) | ![صفحهٔ نمونه در موبایل](docs/screenshots/site-mobile.jpg) |

![پنل ویرایش با پیش‌نمایش زنده](docs/screenshots/panel.png)

## شروع سریع (برای همه)

1. **Python 3.10 یا جدیدتر** را از [python.org](https://www.python.org/downloads/) نصب کنید. در ویندوز، هنگام نصب تیک **Add python.exe to PATH** را بزنید.
2. در بالای همین صفحه روی **Code** و بعد **Download ZIP** بزنید و فایل را از حالت فشرده خارج کنید.
3. در ویندوز روی **`start.bat`** دوبار کلیک کنید. در macOS یا Linux در ترمینال `./start.sh` را اجرا کنید.
4. مرورگر خودش پنل را روی `http://127.0.0.1:8765` باز می‌کند. نام، عنوان شغلی و زبان سایت را بنویسید و **شروع** را بزنید.

اگر دوبار کلیک کار نکرد، در پوشهٔ پروژه این دستور را اجرا کنید:

```
python panel/server.py
```

برای بستن پنل، پنجرهٔ سیاه (ترمینال) را ببندید یا در آن `Ctrl+C` بزنید.

## افزودن، ویرایش و حذف دستاوردها

همهٔ کارها در پنل انجام می‌شود و با هر ذخیره، پیش‌نمایش سمت چپ به‌روز می‌شود.

| کار | روش |
|---|---|
| **افزودن** | در تب «دستاوردها» روی **افزودن دستاورد** بزنید، فرم را پر کنید و **ذخیره** را بزنید. |
| **ویرایش** | کنار هر دستاورد روی **ویرایش** بزنید. |
| **حذف** | روی **حذف** بزنید و تأیید کنید. |
| **دستاورد ویژه** | در فرم، گزینهٔ «دستاورد ویژه» را بزنید تا بالای صفحه و بزرگ‌تر نمایش داده شود. |
| **عکس پروفایل** | در تب «پروفایل» روی **انتخاب عکس** بزنید (JPG، PNG یا WebP). با **حذف عکس**، مُهر حروف اول نامتان جای آن را می‌گیرد. |
| **زبان سایت** | در تب «پروفایل»، گزینهٔ **زبان سایت** را فارسی یا English کنید. |

نکته‌ها:
- **تاریخ** را به یکی از این شکل‌ها بنویسید: `2025` یا `2025-06` یا `2025-06-15`. مواردی که تاریخ ندارند (مثلاً مهارت‌ها) در طبقهٔ «بدون تاریخ» قرار می‌گیرند.
- **دسته‌بندی** متن آزاد است (پروژه، تجربه، مهارت، گواهینامه، …). دکمه‌های فیلتر و رنگ هر دسته خودکار ساخته می‌شوند.
- **تگ‌ها** را با ویرگول جدا کنید: `Python, Figma, رهبری تیم`.

## انتشار روی GitHub Pages

روی **انتشار روی GitHub** بزنید. پنل این مراحل را یکی‌یکی جلو می‌برد:

1. **پیش‌نمایش:** سایت را دقیقاً همان‌طور که منتشر می‌شود در اندازهٔ موبایل، تبلت و دسکتاپ ببینید.
2. **اتصال به GitHub** (فقط بار اول):
   - اگر حساب ندارید، در [github.com/signup](https://github.com/signup) رایگان ثبت‌نام کنید.
   - در پنل روی «صفحهٔ ساخت توکن» بزنید. صفحه‌ای با تنظیمات آماده باز می‌شود. پایین آن **Generate token** را بزنید.
   - توکن را کپی کنید و در پنل بچسبانید.
3. **نشانی سایت:**
   - `USERNAME.github.io` (پیشنهادی)
   - یا یک نام دلخواه، مثلاً `USERNAME.github.io/cv`
4. **تأیید و انتشار:** فهرست فایل‌ها را ببینید و **انتشار** را بزنید.

GitHub بین چند ثانیه تا دو دقیقه طول می‌کشد تا سایت در دسترس باشد. برای به‌روزرسانی‌های بعدی کافی است دوباره **انتشار** را بزنید.

> پنل اگر ببیند مخزن مقصد سایت دیگری دارد که با ویترین ساخته نشده، تا تأیید صریح شما چیزی را جایگزین نمی‌کند.

## استفاده با ایجنت‌های هوش مصنوعی (MCP و Skill)

می‌توانید به دستیار هوش مصنوعی‌تان بگویید: «پروژهٔ فروشگاه آنلاینی که پارسال ساختم را با سطح سنیور به رزومه‌ام اضافه کن» یا «این CV را به ویترین تبدیل کن». ایجنت تغییرات را در `my-data/achievements.json` ذخیره می‌کند و همان اعتبارسنجی پنل روی آن انجام می‌شود.

### سرور MCP

فایل `mcp/server.py` یک سرور MCP روی stdio است و فقط به Python نیاز دارد. آن را با **مسیر کامل** پوشهٔ پروژه به ایجنت معرفی کنید.

**Claude Code:**

```
claude mcp add vitrine -- python C:/path/to/vitrine/mcp/server.py
```

**Claude Desktop، Cursor، VS Code و دیگر ابزارها** (در فایل تنظیمات MCP همان ابزار):

```json
{
  "mcpServers": {
    "vitrine": {
      "command": "python",
      "args": ["C:/path/to/vitrine/mcp/server.py"]
    }
  }
}
```

در macOS و Linux به‌جای `python` معمولاً `python3` بنویسید.

| ابزار | کار |
|---|---|
| `get_portfolio` | خواندن پروفایل و همهٔ دستاوردها (با شمارهٔ هر کدام) |
| `set_profile` | ساخت یا ویرایش پروفایل؛ فقط فیلدهای داده‌شده تغییر می‌کنند |
| `add_achievement` | افزودن دستاورد (فقط عنوان الزامی است) |
| `update_achievement` | ویرایش یک دستاورد با شماره‌اش |
| `remove_achievement` | حذف یک دستاورد |
| `build_site` | اعتبارسنجی و ساخت سایت در `dist/` |

ابزاری برای انتشار یا push وجود ندارد. برای انتشار، پنل را باز کنید و بعد از دیدن پیش‌نمایش خودتان تأیید کنید.

### Skill

پوشهٔ `skills/vitrine/` یک [Agent Skill](https://agentskills.io) است: دستورالعمل کوتاهی که به ایجنت می‌گوید داده را چطور بنویسد، چه چیزی را نپرسیده اضافه نکند و چه اطلاعاتی را هرگز وارد نکند. برای Claude Code آن را در `.claude/skills/` پروژه یا `~/.claude/skills/` کپی کنید. ایجنت‌های دیگر هم می‌توانند فایل `SKILL.md` را مستقیم بخوانند. اگر MCP در دسترس نباشد، Skill به ایجنت یاد می‌دهد فایل JSON را مستقیم ویرایش کند و `python make.py` را اجرا کند.

## ساختار داده

اطلاعات شما در یک فایل JSON ساده نگه‌داری می‌شود: `my-data/achievements.json`. پنل این فایل را برایتان می‌نویسد، اما می‌توانید آن را با هر ویرایشگر متنی هم تغییر دهید.

```json
{
  "profile": {
    "name": "سارا احمدی",
    "title": "طراح محصول",
    "tagline": "طراحی تجربه‌های ساده برای محصولات پیچیده",
    "about": "معرفی کوتاه",
    "location": "تهران",
    "lang": "fa",
    "photo": "photo.webp",
    "links": [{ "title": "LinkedIn", "url": "https://www.linkedin.com/in/username" }]
  },
  "achievements": [
    {
      "date": "2025-06",
      "title": "بازطراحی اپلیکیشن بانکی",
      "description": "کاهش ۳۰٪ زمان انجام تراکنش",
      "category": "پروژه",
      "tags": ["Figma", "UX Research"],
      "level": "Senior",
      "featured": true,
      "links": [{ "title": "مطالعهٔ موردی", "url": "https://example.com/case-study" }]
    }
  ]
}
```

| فیلد دستاورد | الزامی | مقدار |
|---|---|---|
| `title` | بله | متن |
| `date` | خیر | `YYYY` یا `YYYY-MM` یا `YYYY-MM-DD` |
| `description` | خیر | متن |
| `category` | خیر | متن آزاد |
| `tags` | خیر | فهرست متن |
| `level` | خیر | `Intern` (کارآموز)، `Junior` (جونیور)، `Mid-level` (میدلول)، `Senior` (سنیور) |
| `featured` | خیر | `true` یا `false` |
| `links` | خیر | فهرست `{ "title", "url" }`، فقط `https://`، `http://` یا `mailto:` |

فیلد `photo` در پروفایل نام فایل عکس کنار همین JSON است. فیلد ناشناخته یا مقدار نامعتبر با یک پیام خطای روشن رد می‌شود و سایت ساخته نمی‌شود.

## ساختار فایل‌ها

```
start.bat / start.sh        اجرای پنل با یک کلیک
panel/                      پنل محلی: server.py، ghpublish.py (انتشار با GitHub API) و رابط کاربری
build.py                    اعتبارسنجی داده و ساخت HTML در dist/
make.py                     یک دستور برای اعتبارسنجی، تست و ساخت
manage.py                   ویرایش داده از ترمینال (جایگزین پنل)
mcp/server.py               سرور MCP برای ایجنت‌های هوش مصنوعی
skills/vitrine/SKILL.md     Skill برای ایجنت‌ها
static/                     style.css، app.js، theme.js و fonts/ سایت
data/sample.json            محتوای همین صفحهٔ نمونه
my-data/                    اطلاعات و عکس شما (بیرون از Git، ساخته‌شده توسط پنل)
dist/                       خروجی ساخته‌شده و قابل انتشار
tests/ و panel/test_panel.py  تست‌ها (شامل تست پروتکل MCP)
docs/screenshots/           تصاویر همین راهنما
```

## حریم خصوصی و امنیت

- **اطلاعات شما** در `my-data/` می‌ماند. این پوشه در `.gitignore` است و به مخزن ابزار نمی‌رود. فقط سایت ساخته‌شده (`dist/`) در حساب خودتان منتشر می‌شود.
- **توکن GitHub** در پوشهٔ کاربری شما (`~/.vitrine/settings.json`)، بیرون از پروژه، ذخیره می‌شود و فقط به `api.github.com` فرستاده می‌شود. با **قطع اتصال** در پنل حذف می‌شود. می‌توانید آن را در [تنظیمات GitHub](https://github.com/settings/tokens) هم باطل کنید.
- **پنل** فقط روی `127.0.0.1` در دسترس است و درخواست‌های تغییر بدون توکن تصادفی همان جلسه پذیرفته نمی‌شوند.
- **سایت:**
  - همهٔ ورودی‌ها هنگام ساخت HTML امن می‌شوند (escape).
  - لینک‌های خطرناک مثل `javascript:` رد می‌شوند.
  - لینک‌های خارجی `rel="noopener noreferrer"` دارند.
  - صفحه سیاست امنیتی (CSP) سخت‌گیرانه دارد.
- **جلوگیری از نشت:** اگر در متن‌ها نشانه‌ای از کلید API، توکن یا رمز باشد، ساخت سایت متوقف می‌شود.
- **یادآوری:** هر چه در دستاوردها بنویسید عمومی خواهد شد. شمارهٔ تلفن، آدرس منزل یا اطلاعات محرمانه ننویسید.

## رفع مشکلات رایج

| مشکل | راه‌حل |
|---|---|
| `start.bat` باز و فوراً بسته می‌شود | Python نصب نیست یا تیک «Add to PATH» زده نشده. Python را دوباره نصب کنید. |
| «توکن معتبر نیست» | یک توکن تازه بسازید و دوباره متصل شوید. |
| «GitHub اجازه نداد» | توکن باید دسترسی `public_repo` داشته باشد. لینک داخل پنل همین را انتخاب می‌کند. |
| «مخزن محتوای دیگری دارد» | نشانی دیگری انتخاب کنید، یا اگر مطمئنید جایگزینی را تأیید کنید. |
| سایت بعد از انتشار باز نمی‌شود | تا دو دقیقه صبر کنید و صفحه را با `Ctrl+F5` تازه کنید. |
| پنل گفت Pages خودکار فعال نشد | در GitHub به `Settings ← Pages` بروید و Branch را `main` و پوشه را `/ (root)` بگذارید. |
| پورت 8765 مشغول است | `python panel/server.py --port 8800` را اجرا کنید. |

## برای توسعه‌دهندگان

فقط کتابخانهٔ استاندارد Python لازم است و `pip install` ندارد.

```
python make.py                              اعتبارسنجی، تست و ساخت سایت
python -m unittest discover -s panel        تست‌های پنل و انتشار (بدون اینترنت)
python -m http.server 8000 --directory dist دیدن خروجی در http://localhost:8000
python manage.py add                        افزودن دستاورد از ترمینال
```

- **تکنولوژی:** Python 3 (کتابخانهٔ استاندارد)، HTML معنایی، CSS (متغیرها و `light-dark()`)، JavaScript ساده بدون فریم‌ورک، GitHub REST API و GitHub Actions.
- **ساخت:** `build.py` داده را اعتبارسنجی می‌کند و `dist/` را می‌سازد. متغیر محیطی `VITRINE_SITE_URL` آدرس نهایی را برای canonical، Open Graph و sitemap تعیین می‌کند.
- **نسخهٔ آنلاین همین مخزن:** با هر push روی `main`، workflow موجود در `.github/workflows/pages.yml` صفحهٔ نمونه (`data/sample.json`) را می‌سازد و منتشر می‌کند. اگر fork کرده‌اید، در تنظیمات مخزن `Settings ← Pages ← Source: GitHub Actions` را انتخاب کنید.
- **انتشار سایت کاربر:** `panel/ghpublish.py` مخزن را می‌سازد، فایل‌ها را در یک commit می‌فرستد و Pages را فعال می‌کند.

## مجوز

- کد تحت مجوز [MIT](LICENSE) منتشر شده است.
- فونت Vazirmatn تحت مجوز [SIL Open Font License 1.1](static/fonts/OFL.txt) است.

---

<a id="english"></a>

## English

**Vitrine** is a free, open-source **online resume builder** and **personal portfolio website** generator. Fill in your profile and achievements in a local panel, check the live preview, and publish a fast, accessible **resume website** to **GitHub Pages** in your own account. No coding, no server, no Git installation needed.

**Features:** local editing panel with live mobile/tablet/desktop preview · profile photo · Persian (RTL) or English site · featured achievements and a year-by-year timeline · professional levels (Intern, Junior, Mid-level, Senior) · category filter and search · light/dark mode · MCP server and Agent Skill so any AI agent (Claude, Cursor, VS Code…) can add and edit achievements and build the site, while publishing stays with you · SEO (meta tags, Open Graph, Schema.org `ProfilePage`, sitemap.xml, robots.txt) · ~150 KB, no external requests · one-click publishing with a preview and explicit confirmation every time · your personal data never enters this repository.

**Quick start:** install Python 3.10+, download this repository, run `start.bat` (Windows) or `./start.sh` (macOS/Linux), and follow the panel. To publish, click **انتشار روی GitHub** (Publish to GitHub). The panel walks you through creating a GitHub token, picking an address such as `username.github.io`, and confirming.

**AI agents:** run `python mcp/server.py` as a stdio MCP server (tools: `get_portfolio`, `set_profile`, `add_achievement`, `update_achievement`, `remove_achievement`, `build_site`) or give your agent `skills/vitrine/SKILL.md`.

**License:** MIT. The bundled Vazirmatn font is under the SIL Open Font License 1.1.
