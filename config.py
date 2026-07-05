"""
إعدادات بوت تحميل الفيديوهات
تُقرأ القيم من متغيرات البيئة (.env) أو تستخدم القيم الافتراضية
"""
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# تحميل متغيرات البيئة من ملف .env
load_dotenv()

# ========== إعداد السجل (Logger) ==========
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_DIR = Path(os.getenv("LOG_DIR", str(Path(__file__).parent.absolute() / "logs")))
LOG_DIR.mkdir(parents=True, exist_ok=True)

# تنسيق السجل
LOG_FORMAT = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format=LOG_FORMAT,
    datefmt=DATE_FORMAT,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_DIR / "bot.log", encoding="utf-8"),
    ],
)

logger = logging.getLogger("telegram-bot")
logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

# ========== إعدادات البوت ==========
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
    raise ValueError(
        "❌ لم يتم العثور على BOT_TOKEN!\n"
        "الرجاء إنشاء ملف .env وإضافة: BOT_TOKEN=your_token_here"
    )

# قائمة المستخدمين المسموح لهم (فارغة = السماح للجميع)
ALLOWED_USER_IDS = [
    int(uid.strip())
    for uid in os.getenv("ALLOWED_USER_IDS", "").split(",")
    if uid.strip().isdigit()
]

# معرف المشرف (اختياري)
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or "0")

# ========== إعدادات التحميل ==========
# مجلد التنزيلات المؤقتة
BASE_DIR = Path(__file__).parent.absolute()
DOWNLOAD_DIR = Path(os.getenv("DOWNLOAD_DIR", str(BASE_DIR / "downloads")))
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# الحد الأقصى لحجم الملف المرسل عبر تيليجرام (50 ميجابايت للبوتات العادية)
# ملاحظة: لرفع حتى 2 جيجابايت استخدم Telegram Bot API Local
MAX_FILE_SIZE_BYTES = int(os.getenv("MAX_FILE_SIZE_BYTES", str(50 * 1024 * 1024)))

# الحد الأقصى لمدة الفيديو (بالثواني) - 30 دقيقة افتراضياً
MAX_VIDEO_DURATION = int(os.getenv("MAX_VIDEO_DURATION", str(30 * 60)))

# ========== إعدادات yt-dlp ==========
# مسار ffmpeg - اكتشاف تلقائي أو من متغيرات البيئة
# yt-dlp يتوقع مساراً للمجلد الذي يحتوي على ffmpeg أو المسار الكامل للملف
import shutil as _shutil

_FFMPEG_CANDIDATES = [
    os.getenv("FFMPEG_PATH", ""),
    "ffmpeg",  # البحث في PATH
    "/usr/bin/ffmpeg",
    "/usr/local/bin/ffmpeg",
    "/opt/homebrew/bin/ffmpeg",
]

# العثور على ffmpeg
FFMPEG_PATH = ""
for _candidate in _FFMPEG_CANDIDATES:
    if not _candidate:
        continue
    _found = _shutil.which(_candidate) if _candidate == "ffmpeg" else _candidate
    if _found and os.path.exists(_found):
        FFMPEG_PATH = _found
        break

if not FFMPEG_PATH:
    logger.warning(
        "لم يتم العثور على ffmpeg! بعض الميزات (دمج الفيديو، استخراج الصوت) لن تعمل. "
        "ثبّت ffmpeg: apt install ffmpeg (أو brew install ffmpeg على macOS)"
    )
else:
    logger.info(f"تم العثور على ffmpeg: {FFMPEG_PATH}")

# مهلة التحميل بالثواني (10 دقائق)
DOWNLOAD_TIMEOUT = int(os.getenv("DOWNLOAD_TIMEOUT", "600"))

# عدد المحاولات عند الفشل
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))

# User-Agent مخصص (اختياري)
USER_AGENT = os.getenv(
    "USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
)

# ========== إعدادات yt-dlp الافتراضية ==========
# مسار ملف الكوكيز (اختياري - لمنصات تتطلب تسجيل الدخول مثل YouTube)
# لإنشاء الملف: استخدم إضافة "Get cookies.txt" في المتصفح
COOKIES_FILE = os.getenv("COOKIES_FILE", "")
if COOKIES_FILE and not os.path.isabs(COOKIES_FILE):
    COOKIES_FILE = str(Path(__file__).parent.absolute() / COOKIES_FILE)
if COOKIES_FILE and os.path.exists(COOKIES_FILE):
    logger.info(f"سيتم استخدام ملف الكوكيز: {COOKIES_FILE}")
elif COOKIES_FILE:
    logger.warning(f"ملف الكوكيز غير موجود: {COOKIES_FILE}")

YDL_BASE_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "nocheckcertificate": True,
    "noplaylist": True,
    "ignoreerrors": True,
    "socket_timeout": 30,
    "retries": 3,
    "http_headers": {
        "User-Agent": USER_AGENT,
        "Accept-Language": "ar,en;q=0.9",
    },
    # استخدام IPv4 فقط (أكثر استقراراً على معظم الاستضافات)
    "force_ipv4": True,
    # دعم الكوكيز (إن وُجد)
    **({"cookiefile": COOKIES_FILE} if COOKIES_FILE and os.path.exists(COOKIES_FILE) else {}),
}

# الجودات المتاحة للاختيار
QUALITY_OPTIONS = [
    ("best", "أفضل جودة متاحة", "🌟"),
    ("1080", "1080p - Full HD", "💎"),
    ("720", "720p - HD", "📺"),
    ("480", "480p - متوسط", "📱"),
    ("360", "360p - منخفض", "🎞️"),
]

# ========== إعدادات السجل (المتقدمة) ==========
# تفعيل وضع التصحيح
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# ========== رسائل الترحيب ==========
# رابط قناة البوت (اختياري - للاشتراك الإجباري)
CHANNEL_URL = os.getenv("CHANNEL_URL", "")

# هل يجب الاشتراك في القناة قبل الاستخدام؟
FORCE_SUBSCRIPTION = os.getenv("FORCE_SUBSCRIPTION", "false").lower() == "true"


def is_user_allowed(user_id: int) -> bool:
    """التحقق مما إذا كان المستخدم مسموحاً له باستخدام البوت"""
    if not ALLOWED_USER_IDS:  # قائمة فارغة = السماح للجميع
        return True
    return user_id in ALLOWED_USER_IDS


def is_admin(user_id: int) -> bool:
    """التحقق مما إذا كان المستخدم مشرفاً"""
    return ADMIN_ID != 0 and user_id == ADMIN_ID


def print_config():
    """طباعة الإعدادات الحالية (للتشخيص)"""
    print("═══ إعدادات البوت ═══")
    print(f"  المجلد الرئيسي:    {BASE_DIR}")
    print(f"  مجلد التنزيلات:    {DOWNLOAD_DIR}")
    print(f"  مجلد السجلات:      {LOG_DIR}")
    print(f"  الحد الأقصى للحجم:  {MAX_FILE_SIZE_BYTES // (1024*1024)} ميجابايت")
    print(f"  الحد الأقصى للمدة:  {MAX_VIDEO_DURATION // 60} دقيقة")
    print(f"  السماح للجميع:     {not ALLOWED_USER_IDS}")
    print(f"  وضع التصحيح:       {DEBUG}")
    print("═════════════════════")
