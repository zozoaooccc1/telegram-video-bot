# 🤖 بوت تيليجرام لتحميل الفيديوهات

<div dir="rtl">

بوت تيليجرام متكامل لتحميل الفيديوهات من جميع منصات التواصل الاجتماعي. يدعم أكثر من 1000 موقع بما فيها يوتيوب، تيك توك، إنستغرام، تويتر، فيسبوك، وغيرها الكثير.

## ✨ المميزات

- 🌐 **دعم واسع للمنصات**: يوتيوب، تيك توك، إنستغرام، تويتر/إكس، فيسبوك، وأكثر من 1000 موقع
- 🎬 **اختيار الجودة**: 1080p، 720p، 480p، 360p، أو أفضل جودة متاحة
- 🎵 **استخراج الصوت**: تحويل الفيديو إلى MP3 بجودة عالية (192kbps)
- 📊 **تتبع التقدم**: شريط تقدم مرئي أثناء التحميل
- 🌍 **واجهة عربية كاملة**: جميع الرسائل والأزرار بالعربية
- 🔒 **خصوصية عالية**: حذف جميع الملفات فور إرسالها
- ⚡ **سريع وفعال**: معالجة متعددة الطلبات في وقت واحد
- 🆓 **مجاني تماماً**: بدون أي رسوم أو اشتراكات
- 🐳 **جاهز للنشر**: يدعم Docker، Railway، Render، Koyeb، والمزيد

## 📋 المتطلبات

- Python 3.9 أو أحدث
- FFmpeg (لتحويل الفيديو ودمج الصوت)
- رمز بوت من [@BotFather](https://t.me/BotFather)

## 🚀 التثبيت السريع

### 1️⃣ استنساخ المشروع

```bash
git clone <repository-url>
cd telegram-video-bot
```

### 2️⃣ تثبيت الاعتماديات

```bash
# تثبيت FFmpeg (Ubuntu/Debian)
sudo apt update && sudo apt install -y ffmpeg

# تثبيت حزم Python
pip install -r requirements.txt
```

> **للنظام macOS**: `brew install ffmpeg`
> **للويندوز**: حمّل FFmpeg من [ffmpeg.org](https://ffmpeg.org/download.html)

### 3️⃣ إعداد متغيرات البيئة

```bash
# نسخ ملف المثال
cp .env.example .env

# تحرير الملف وإضافة رمز البوت
nano .env
```

أضف الرمز الذي حصلت عليه من BotFather:

```env
BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
ADMIN_ID=123456789
```

### 4️⃣ تشغيل البوت

```bash
python bot.py
```

ستظهر رسالة `البوت يعمل الآن!` 🎉

## 🐳 التشغيل بـ Docker

### الطريقة الأسهل (Docker Compose):

```bash
# إنشاء ملف .env أولاً
cp .env.example .env
# عدّل القيم...

# بناء وتشغيل الحاوية
docker-compose up -d

# عرض السجلات
docker-compose logs -f

# إيقاف البوت
docker-compose down
```

### باستخدام Docker مباشرة:

```bash
# بناء الصورة
docker build -t telegram-video-bot .

# تشغيل الحاوية
docker run -d --name bot \
  --env-file .env \
  -v $(pwd)/logs:/app/logs \
  --restart unless-stopped \
  telegram-video-bot
```

## ☁️ النشر على الاستضافات المجانية

> 💡 **ملاحظة**: معظم الاستضافات المجانية لها حدود (ذاكرة، معالج، وقت نوم). البوت يستخدم Polling الذي يعمل على جميع الاستضافات.

### 1️⃣ Railway (موصى به - $5 رصيد مجاني شهرياً)

1. اذهب إلى [railway.app](https://railway.app) وسجّل بـ GitHub
2. اضغط `New Project` → `Deploy from GitHub repo`
3. اختر مستودع المشروع
4. أضف متغيرات البيئة:
   - `BOT_TOKEN` = رمز البوت
   - `ADMIN_ID` = معرفك (اختياري)
5.Railway سيكتشف `Procfile` تلقائياً ويشغّل البوت

### 2️⃣ Render (مجاني - مع وقت نوم)

1. اذهب إلى [render.com](https://render.com) وسجّل
2. اضغط `New` → `Background Worker` (مهم: ليس Web Service)
3. اربط مستودع GitHub
4. إعدادات البناء:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
5. أضف متغيرات البيئة (`BOT_TOKEN` وغيرها)
6. اضغط `Create Background Worker`

> ⚠️ **تحذير**: الخطة المجانية على Render تتوقف بعد 15 دقيقة من عدم النشاط. لتجنب ذلك، استخدم خدمة مثل [cron-job.org](https://cron-job.org) لإرسال طلب كل 10 دقائق.

### 3️⃣ Koyeb (مجاني - الأفضل)

1. اذهب إلى [koyeb.com](https://koyeb.com) وسجّل
2. اضغط `Create Service` → `GitHub`
3. اختر المستودع
4. اضبط:
   - **Builder**: Dockerfile
   - **Instance Type**: Free
5. أضف متغيرات البيئة
6. اضغط `Deploy`

> ✅ Koyeb لا تتوقف، مما يجعلها الأفضل للبوتات.

### 4️⃣ Fly.io (مجاني مع حدود)

```bash
# تثبيت flyctl
curl -L https://fly.io/install.sh | sh

# تسجيل الدخول
fly auth login

# إنشاء التطبيق
fly launch --no-deploy

# تعيين الأسرار
fly secrets set BOT_TOKEN=your_token_here
fly secrets set ADMIN_ID=your_admin_id

# النشر
fly deploy
```

### 5️⃣ PythonAnywhere (مجاني مع حدود)

1. اذهب إلى [pythonanywhere.com](https://pythonanywhere.com)
2. اذهب إلى `Files` وارفع ملفات المشروع
3. افتح `Bash` ونفّذ:
   ```bash
   pip3 install --user -r requirements.txt
   ```
4. اذهب إلى `Tasks` وأضف مهمة:
   ```
   python3 /home/username/bot.py
   ```

> ⚠️ PythonAnywhere المجاني لا يدعم العمليات الطويلة. قد تحتاج لخطة مدفوعة.

## 🔧 الإعدادات المتقدمة

### متغيرات البيئة الكاملة:

| المتغير | الافتراضي | الوصف |
|---------|-----------|-------|
| `BOT_TOKEN` | (مطلوب) | رمز البوت من BotFather |
| `ADMIN_ID` | `0` | معرف المشرف |
| `ALLOWED_USER_IDS` | (فارغ) | قائمة المستخدمين المسموح لهم |
| `MAX_FILE_SIZE_BYTES` | `52428800` | الحد الأقصى لحجم الملف (50MB) |
| `MAX_VIDEO_DURATION` | `1800` | الحد الأقصى لمدة الفيديو (ثانية) |
| `DOWNLOAD_TIMEOUT` | `600` | مهلة التحميل (ثانية) |
| `FFMPEG_PATH` | `ffmpeg` | مسار FFmpeg |
| `LOG_LEVEL` | `INFO` | مستوى السجل |
| `DEBUG` | `false` | وضع التصحيح |

### رفع حد حجم الملفات إلى 2 جيجابايت

بشكل افتراضي، حد تيليجرام للبوتات هو 50 ميجابايت. لرفع الحد إلى 2 جيجابايت:

1. ثبّت [Telegram Bot API Local Server](https://github.com/tdlib/telegram-bot-api) على خادم VPS
2. أضف المتغيرات التالية في `.env`:
   ```env
   BOT_API_URL=http://localhost:8081
   MAX_FILE_SIZE_BYTES=2147483648
   ```

3. عدّل `bot.py` لإضافة:
   ```python
   from telegram.request import BaseRequest
   # استخدم base_url=BOT_API_URL عند بناء التطبيق
   ```

## 📖 دليل الاستخدام

### للأوامر الأساسية:

| الأمر | الوصف |
|-------|-------|
| `/start` | بدء استخدام البوت |
| `/help` | عرض دليل الاستخدام |
| `/about` | معلومات عن البوت |
| `/stats` | إحصائيات (للمشرف فقط) |

### لتحميل فيديو:

1. أرسل رابط الفيديو من أي منصة
2. ستظهر خيارات الجودة:
   - 🌟 أفضل جودة
   - 💎 1080p
   - 📺 720p
   - 📱 480p
   - 🎞️ 360p
3. اختر الجودة أو اضغط "🎵 استخراج الصوت MP3"
4. انتظر التحميل — ستصلك رسالة بالتقدم
5. سيصل الفيديو أو الملف الصوتي

## 🛠️ استكشاف الأخطاء وإصلاحها

### المشكلة: `ModuleNotFoundError`

```bash
# تأكد من تثبيت الحزم
pip install -r requirements.txt

# أو استخدم virtualenv
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

### المشكلة: `ffmpeg not found`

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (chocolatey)
choco install ffmpeg
```

### المشكلة: `Unauthorized` أو `Conflict`

- تأكد من صحة `BOT_TOKEN`
- تأكد من عدم تشغيل نسختين من البوت في نفس الوقت
- انتظر 5 دقائق وأعد المحاولة

### المشكلة: بطء التحميل على VPS

```bash
# تحديث yt-dlp
pip install -U yt-dlp

# فحص اتصال الإنترنت
curl -s https://www.youtube.com -o /dev/null -w "%{time_total}s\n"
```

### المشكلة: بعض الفيديوهات لا تعمل

- قد يكون الفيديو خاصاً أو محذوفاً
- قد يكون مقيداً جغرافياً
- تحقق من [قائمة المنصات المدعومة](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)

## 📁 هيكل المشروع

```
telegram-video-bot/
├── bot.py              # الملف الرئيسي - نقطة الدخول
├── config.py           # إعدادات البوت
├── downloader.py       # وحدة تحميل الفيديوهات (yt-dlp)
├── keyboards.py        # لوحات المفاتيح التفاعلية
├── ui_messages.py      # الرسائل العربية
├── requirements.txt    # حزم Python المطلوبة
├── .env.example        # قالب متغيرات البيئة
├── .gitignore          # ملفات مستثناة من Git
├── Dockerfile          # لتشغيل البوت في Docker
├── docker-compose.yml  # لتشغيل البوت بسهولة
├── Procfile            # للنشر على Heroku/Railway
├── railway.json        # إعدادات Railway
├── render.yaml         # إعدادات Render
├── runtime.txt         # إصدار Python
├── README.md           # هذا الملف
├── downloads/          # مجلد التنزيلات المؤقتة
└── logs/               # مجلد السجلات
```

## 🔐 الأمان والخصوصية

- ✅ لا نخزن أي بيانات للمستخدمين
- ✅ يتم حذف جميع الملفات فور إرسالها
- ✅ لا نحتفظ بسجلات للروابط
- ✅ البوت مفتوح المصدر ويمكنك مراجعته

## 🍪 حل مشكلة YouTube Anti-Bot

قد تواجه خطأ `Sign in to confirm you're not a bot` عند تحميل فيديوهات YouTube من السيرفرات. الحل:

### الطريقة 1: استخدام ملف الكوكيز (موصى به)

1. ثبّت إضافة [Get cookies.txt](https://chromewebstore.google.com/detail/get-cookiestxt/bgaddhkoddajcdgocglldofjekigamnk) في متصفحك
2. سجّل الدخول إلى YouTube في المتصفح
3. اضغط على الإضافة واختر "Export" → احفظ الملف باسم `cookies.txt`
4. ضع الملف في مجلد المشروع
5. أضف في `.env`:
   ```env
   COOKIES_FILE=cookies.txt
   ```
6. أعد تشغيل البوت

### الطريقة 2: استخدام الخيارات من المتصفح

```bash
yt-dlp --cookies-from-browser chrome "URL"
```

### ملاحظات مهمة

- ⚠️ لا تشارك ملف الكوكيز مع أحد (يحتوي على جلسة تسجيل دخولك)
- 🔄 حدّث ملف الكوكيز كل أسبوع تقريباً
- 🌍 بعض الدول قد تحتاج VPN للوصول لـ YouTube
- 💡 المنصات الأخرى (TikTok, Instagram, Twitter) لا تحتاج عادةً كوكيز

## 📊 المنصات المدعومة

يشمل البوت دعم أكثر من 1000 موقع عبر yt-dlp، أبرزها:

| المنصة | الدعم |
|--------|-------|
| YouTube | ✅ فيديوهات + Shorts + Live |
| TikTok | ✅ بدون علامة مائية |
| Instagram | ✅ Reels + منشورات + قصص |
| Twitter/X | ✅ فيديوهات و GIFs |
| Facebook | ✅ فيديوهات عامة و Reels |
| Vimeo | ✅ |
| Dailymotion | ✅ |
| Twitch | ✅ المقاطع |
| SoundCloud | ✅ صوت |
| Pinterest | ✅ |
| Reddit | ✅ |
| LinkedIn | ✅ |
| Snapchat | ✅ |
| Bandcamp | ✅ صوت |
| Bilibili | ✅ |

للقائمة الكاملة: [supported sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)

## ❓ الأسئلة الشائعة

<details>
<summary><b>هل البوت مجاني؟</b></summary>

نعم، البوت مجاني 100% ومفتوح المصدر. الاستضافة المجانية متاحة على عدة منصات كما هو موضح أعلاه.

</details>

<details>
<summary><b>ما الحد الأقصى لحجم الفيديو؟</b></summary>

- **50 ميجابايت** افتراضياً (حد تيليجرام للبوتات)
- **2 جيجابايت** باستخدام Telegram Bot API Local (يتطلب VPS)

</details>

<details>
<summary><b>لماذا لا يعمل تحميل بعض الفيديوهات؟</b></summary>

الأسباب المحتملة:
- الفيديو خاص أو محذوف
- الفيديو مقيد جغرافياً
- المنصة تطلب تسجيل الدخول
- الفيديو يتجاوز الحد الأقصى للمدة (30 دقيقة)

</details>

<details>
<summary><b>هل يدعم البوت قوائم التشغيل؟</b></summary>

حالياً لا. لتفعيل الدعم، عدّل `YDL_BASE_OPTS` في `config.py`:
```python
"noplaylist": False,
```

</details>

<details>
<summary><b>كيف أضيف قيوداً على المستخدمين؟</b></summary>

في ملف `.env`:
```env
ALLOWED_USER_IDS=123456789,987654321
```

</details>

## 📜 الترخيص

هذا المشروع مفتوح المصدر ومتاح للاستخدام التعليمي والشخصي.

## 🤝 المساهمة

المساهمات مرحب بها! يمكنك:
- الإبلاغ عن الأخطاء
- اقتراح ميزات جديدة
- إرسال طلبات السحب (Pull Requests)
- تحسين الترجمات

## 📞 الدعم

- 📧 للأقتراحات والاستفسارات
- 🐛 للإبلاغ عن الأخطاء

---

<div align="center">

**صُنع بحب ❤️ للمجتمع العربي**

</div>

</div>
