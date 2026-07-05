"""
بوت تيليجرام لتحميل الفيديوهات من منصات التواصل الاجتماعي
الملف الرئيسي - نقطة الدخول

الميزات:
  - تحميل من يوتيوب، تيك توك، إنستغرام، تويتر، فيسبوك، وأكثر
  - اختيار جودة الفيديو (1080p, 720p, 480p, 360p)
  - استخراج الصوت بصيغة MP3
  - واجهة عربية كاملة
  - تتبع تقدم التحميل
  - تنظيف تلقائي للملفات المؤقتة
  - خادم HTTP للحفاظ على البوت مستيقظاً على Render
"""
import os
import sys
import json
import time
import hashlib
import asyncio
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional

# إضافة المجلد الحالي إلى PYTHONPATH للسماح بالاستيراد النسبي
sys.path.insert(0, str(Path(__file__).parent.absolute()))

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    BotCommand,
)
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
from telegram.constants import ParseMode, ChatAction

from config import (
    BOT_TOKEN,
    logger,
    DOWNLOAD_DIR,
    MAX_FILE_SIZE_BYTES,
    MAX_VIDEO_DURATION,
    is_user_allowed,
    is_admin,
    DEBUG,
)
from ui_messages import (
    WELCOME_MESSAGE,
    HELP_MESSAGE,
    ABOUT_MESSAGE,
    PROCESSING_URL,
    FETCHING_INFO,
    VIDEO_INFO_TEMPLATE,
    DOWNLOADING_VIDEO,
    DOWNLOADING_AUDIO,
    UPLOADING_FILE,
    SUCCESS_DOWNLOAD,
    SUCCESS_AUDIO,
    ERROR_INVALID_URL,
    ERROR_VIDEO_UNAVAILABLE,
    ERROR_FILE_TOO_LARGE,
    ERROR_DURATION_TOO_LONG,
    ERROR_DOWNLOAD_FAILED,
    ERROR_GENERIC,
    ERROR_NOT_ALLOWED,
    DOWNLOAD_PROGRESS_TEMPLATE,
    STATS_MESSAGE,
    CANCEL_MESSAGE,
    NO_STATS,
    SUPPORTED_PLATFORMS,
)
from keyboards import (
    get_quality_keyboard,
    get_cancel_keyboard,
    parse_callback,
)
from downloader import (
    VideoInfo,
    DownloadProgress,
    DownloadResult,
    extract_video_info,
    download_video,
    download_audio,
    cleanup_file,
    cleanup_old_files,
    is_valid_url,
    format_file_size,
)


# ====================================================================
# تخزين مؤقت لحالات المستخدمين والفيديوهات قيد المعالجة
# ====================================================================
# يخزن معلومات الفيديو لكل رابط مؤقتاً (حتى يتمكن الـ callback من الوصول إليها)
# المفتاح: hash الرابط، القيمة: (معلومات الفيديو، معرف المستخدم)
pending_videos: Dict[str, tuple] = {}

# إحصائيات البوت
stats = {
    "total_downloads": 0,
    "video_downloads": 0,
    "audio_extractions": 0,
    "active_users": set(),
    "last_download": "لم يتم بعد",
}

# قائمة عمليات التحميل النشطة (للإلغاء)
active_downloads: Dict[str, bool] = {}


def generate_url_hash(url: str, user_id: int) -> str:
    """توليد معرف فريد للرابط + المستخدم"""
    unique = f"{url}:{user_id}:{int(time.time())}"
    return hashlib.md5(unique.encode()).hexdigest()[:12]


def format_duration(seconds: int) -> str:
    """تنسيق المدة بالثواني إلى نص مقروء"""
    if not seconds:
        return "غير معروفة"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours} س {minutes} د {secs} ث"
    if minutes > 0:
        return f"{minutes} د {secs} ث"
    return f"{secs} ثانية"


# ====================================================================
# معالجات الأوامر
# ====================================================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالج أمر /start"""
    user = update.effective_user
    if not is_user_allowed(user.id):
        await update.message.reply_text(ERROR_NOT_ALLOWED)
        return

    stats["active_users"].add(user.id)
    logger.info(f"مستخدم جديد بدأ البوت: {user.id} (@{user.username})")

    await update.message.reply_text(WELCOME_MESSAGE)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالج أمر /help"""
    user = update.effective_user
    if not is_user_allowed(user.id):
        await update.message.reply_text(ERROR_NOT_ALLOWED)
        return

    await update.message.reply_text(HELP_MESSAGE)


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالج أمر /about"""
    user = update.effective_user
    if not is_user_allowed(user.id):
        await update.message.reply_text(ERROR_NOT_ALLOWED)
        return

    await update.message.reply_text(ABOUT_MESSAGE)


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالج أمر /stats - عرض إحصائيات البوت"""
    user = update.effective_user
    if not is_user_allowed(user.id):
        await update.message.reply_text(ERROR_NOT_ALLOWED)
        return

    if not is_admin(user.id):
        await update.message.reply_text("🚫 هذا الأمر مخصص للمشرفين فقط.")
        return

    message = STATS_MESSAGE.format(
        total_downloads=stats["total_downloads"],
        audio_extractions=stats["audio_extractions"],
        video_downloads=stats["video_downloads"],
        active_users=len(stats["active_users"]),
        last_download=stats["last_download"],
    )
    await update.message.reply_text(message)


# ====================================================================
# معالج رسائل الروابط
# ====================================================================
async def handle_url_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالج الرسائل النصية - فحص ما إذا كانت رابطاً"""
    user = update.effective_user
    if not is_user_allowed(user.id):
        await update.message.reply_text(ERROR_NOT_ALLOWED)
        return

    text = update.message.text.strip()
    stats["active_users"].add(user.id)

    # التحقق من صحة الرابط
    if not is_valid_url(text):
        await update.message.reply_text(ERROR_INVALID_URL)
        return

    logger.info(f"رابط جديد من {user.id}: {text}")

    # إرسال رسالة "جاري الفحص"
    processing_msg = await update.message.reply_text(PROCESSING_URL)

    try:
        # تحديث الرسالة لـ "جاري جلب المعلومات"
        await processing_msg.edit_text(FETCHING_INFO)

        # استخراج معلومات الفيديو
        video_info = await extract_video_info(text)

        if not video_info:
            await processing_msg.edit_text(ERROR_VIDEO_UNAVAILABLE)
            return

        # التحقق من مدة الفيديو
        if video_info.duration > MAX_VIDEO_DURATION:
            await processing_msg.edit_text(
                ERROR_DURATION_TOO_LONG.format(
                    duration=format_duration(video_info.duration),
                    limit=MAX_VIDEO_DURATION // 60,
                )
            )
            return

        # توليد hash فريد للرابط
        url_hash = generate_url_hash(text, user.id)

        # تخزين معلومات الفيديو مؤقتاً
        pending_videos[url_hash] = (video_info, user.id)

        # إنشاء رسالة المعلومات
        info_message = VIDEO_INFO_TEMPLATE.format(
            title=video_info.title,
            duration=video_info.duration_str,
            view_count=video_info.view_count_str,
            uploader=video_info.uploader,
            platform=video_info.platform or "غير معروفة",
        )

        # إرسال رسالة مع لوحة المفاتيح
        keyboard = get_quality_keyboard(url_hash)
        await processing_msg.edit_text(
            info_message,
            reply_markup=keyboard,
        )

        # جدولة تنظيف pending_videos بعد 10 دقائق
        async def cleanup_pending():
            await asyncio.sleep(600)  # 10 دقائق
            pending_videos.pop(url_hash, None)

        asyncio.create_task(cleanup_pending())

    except Exception as e:
        logger.error(f"خطأ في معالجة الرابط: {e}", exc_info=True)
        await processing_msg.edit_text(ERROR_GENERIC)


# ====================================================================
# معالج أزرار لوحة المفاتيح (Callbacks)
# ====================================================================
async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالج نقرات الأزرار التفاعلية"""
    query = update.callback_query
    user = query.from_user

    if not is_user_allowed(user.id):
        await query.answer("🚫 ليس لديك صلاحية", show_alert=True)
        return

    # الإجابة على الـ callback لإزالة التحميل من الزر
    await query.answer()

    # تحليل بيانات الـ callback
    action, url_hash, value = parse_callback(query.data)

    if action == "c" and value == "cancel":
        # إلغاء العملية
        active_downloads[url_hash] = False  # إشارة للإلغاء
        pending_videos.pop(url_hash, None)
        await query.message.edit_text(CANCEL_MESSAGE)
        return

    # استرجاع معلومات الفيديو
    if url_hash not in pending_videos:
        await query.message.edit_text(
            "⏰ انتهت صلاحية الجلسة.\nأرسل الرابط مرة أخرى. 📎"
        )
        return

    video_info, owner_id = pending_videos[url_hash]

    # التحقق من أن المستخدم هو صاحب الطلب
    if user.id != owner_id:
        await query.message.reply_text(
            "🚫 هذا ليس طلبك. أرسل رابطك الخاص. 📎"
        )
        return

    # معالجة اختيار الجودة أو الصوت
    if action == "q":
        # تحميل الفيديو بالجودة المحددة
        await process_download(
            query.message,
            user.id,
            video_info,
            video_quality=value,
            url_hash=url_hash,
        )
    elif action == "a":
        # استخراج الصوت
        await process_download(
            query.message,
            user.id,
            video_info,
            audio_only=True,
            url_hash=url_hash,
        )


async def process_download(
    message,
    user_id: int,
    video_info: VideoInfo,
    video_quality: Optional[str] = None,
    audio_only: bool = False,
    url_hash: str = "",
):
    """
    تنفيذ عملية التحميل وإرسال الملف

    Args:
        message: كائن الرسالة لتحديثها
        user_id: معرف المستخدم
        video_info: معلومات الفيديو
        video_quality: الجودة المطلوبة (للفيديو)
        audio_only: True لاستخراج الصوت فقط
        url_hash: معرف الرابط
    """
    # إشارة بدء التحميل
    active_downloads[url_hash] = True

    # إنشاء كائن تتبع التقدم
    progress = DownloadProgress()

    # تحديث الرسالة بحالة التحميل
    if audio_only:
        status_text = DOWNLOADING_AUDIO
    else:
        quality_text = {
            "best": "أفضل جودة",
            "1080": "1080p",
            "720": "720p",
            "480": "480p",
            "360": "360p",
        }.get(video_quality, video_quality)
        status_text = DOWNLOADING_VIDEO.format(quality=quality_text)

    status_msg = await message.edit_text(status_text)

    # بدء مهمة تحديث شريط التقدم
    progress_task = asyncio.create_task(
        update_progress_message(status_msg, progress, audio_only)
    )

    try:
        # تنفيذ التحميل
        if audio_only:
            result = await download_audio(video_info.url, progress)
        else:
            result = await download_video(video_info.url, video_quality, progress)

        # إيقاف تحديث التقدم
        progress_task.cancel()
        try:
            await progress_task
        except asyncio.CancelledError:
            pass

        # التحقق من الإلغاء
        if not active_downloads.get(url_hash, True):
            return

        if not result.success:
            await status_msg.edit_text(
                ERROR_DOWNLOAD_FAILED + f"\n\n📝 التفاصيل: {result.error[:200]}"
            )
            return

        # التحقق من حجم الملف
        if result.file_size > MAX_FILE_SIZE_BYTES:
            cleanup_file(result.file_path)
            await status_msg.edit_text(
                ERROR_FILE_TOO_LARGE.format(
                    size=format_file_size(result.file_size),
                    limit=format_file_size(MAX_FILE_SIZE_BYTES),
                )
            )
            return

        # تحديث الرسالة إلى "جاري الإرسال"
        await status_msg.edit_text(UPLOADING_FILE)

        # إرسال الملف
        if audio_only:
            await message.reply_audio(
                audio=open(result.file_path, "rb"),
                caption=SUCCESS_AUDIO.format(
                    size=format_file_size(result.file_size)
                ),
                title=video_info.title[:100],
                performer=video_info.uploader,
                duration=video_info.duration if video_info.duration else None,
            )
            stats["audio_extractions"] += 1
        else:
            await message.reply_video(
                video=open(result.file_path, "rb"),
                caption=SUCCESS_DOWNLOAD.format(
                    size=format_file_size(result.file_size)
                ),
                duration=video_info.duration if video_info.duration else None,
                width=1920,
                height=1080,
                supports_streaming=True,
            )
            stats["video_downloads"] += 1

        # تحديث الإحصائيات
        stats["total_downloads"] += 1
        stats["last_download"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # حذف رسالة الحالة
        try:
            await status_msg.delete()
        except Exception:
            pass

        logger.info(
            f"تم التحميل بنجاح: {video_info.title[:50]} | "
            f"الحجم: {format_file_size(result.file_size)} | "
            f"المستخدم: {user_id}"
        )

    except asyncio.CancelledError:
        logger.info(f"تم إلغاء التحميل للمستخدم {user_id}")
    except Exception as e:
        logger.error(f"خطأ أثناء التحميل: {e}", exc_info=True)
        try:
            await status_msg.edit_text(ERROR_GENERIC)
        except Exception:
            pass
    finally:
        # تنظيف
        active_downloads.pop(url_hash, None)
        pending_videos.pop(url_hash, None)

        # تنظيف الملفات المؤقتة في الخلفية
        if "result" in locals() and result.success:
            cleanup_file(result.file_path)

        # تنظيف الملفات القديمة
        asyncio.create_task(asyncio.to_thread(cleanup_old_files, 1))


async def update_progress_message(message, progress: DownloadProgress, audio_only: bool):
    """
    تحديث رسالة التقدم بشكل دوري

    Args:
        message: كائن الرسالة
        progress: كائن تتبع التقدم
        audio_only: هل هو استخراج صوت؟
    """
    last_percentage = -1

    while True:
        try:
            # انتظار قصير بين التحديثات
            await asyncio.sleep(2)

            # تجنب التحديثات غير الضرورية
            current_percentage = int(progress.percentage)
            if current_percentage == last_percentage and progress.status != "finished":
                continue

            last_percentage = current_percentage

            # بناء نص التقدم
            if progress.status == "finished":
                progress_text = "✅ اكتمل التحميل، جاري المعالجة..."
            elif progress.status == "downloading":
                progress_text = DOWNLOAD_PROGRESS_TEMPLATE.format(
                    percentage=f"{progress.percentage:.1f}",
                    downloaded=progress.format_size(progress.downloaded_bytes),
                    total=progress.format_size(progress.total_bytes) if progress.total_bytes else "?",
                    speed=progress.format_speed(progress.speed),
                    eta=progress.format_eta(progress.eta),
                )
            else:
                progress_text = "⏳ جاري التحضير..."

            # إنشاء شريط تقدم بصري
            if progress.percentage > 0:
                bar_length = 20
                filled = int((progress.percentage / 100) * bar_length)
                bar = "█" * filled + "░" * (bar_length - filled)
                progress_text = f"`{bar}` {progress.percentage:.1f}%\n\n" + progress_text

            await message.edit_text(progress_text)

        except asyncio.CancelledError:
            break
        except Exception as e:
            # تجاهل أخطاء التحديث (مثل "Message not modified")
            if "not modified" not in str(e).lower():
                logger.debug(f"خطأ في تحديث التقدم: {e}")


# ====================================================================
# معالج الأخطاء العام
# ====================================================================
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """معالج الأخطاء العام"""
    logger.error(f"استثناء غير معالج: {context.error}", exc_info=context.error)

    # إرسال رسالة للمستخدم (إذا أمكن)
    if isinstance(update, Update) and update.effective_chat:
        try:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=ERROR_GENERIC,
            )
        except Exception:
            pass


# ====================================================================
# خادم HTTP للحفاظ على البوت مستيقظاً (للاستضافات المجانية مثل Render)
# ====================================================================
class KeepAliveHandler(BaseHTTPRequestHandler):
    """معالج HTTP بسيط يبقي البوت مستيقظاً"""
    
    def do_GET(self):
        """الاستجابة لطلبات GET"""
        if self.path in ['/', '/health', '/ping', '/status']:
            status = {
                "status": "running",
                "bot": "telegram-video-bot",
                "total_downloads": stats["total_downloads"],
                "active_users": len(stats["active_users"]),
                "timestamp": datetime.now().isoformat(),
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            self.wfile.write(json.dumps(status, ensure_ascii=False).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        """كتم سجلات HTTP"""
        pass


def start_keep_alive_server(port: int = 10000):
    """
    بدء خادم HTTP في thread منفصل
    
    Args:
        port: المنفذ (Render يستخدم PORT من البيئة)
    """
    try:
        server = HTTPServer(('0.0.0.0', port), KeepAliveHandler)
        logger.info(f"🌐 خادم HTTP يعمل على المنفذ {port}")
        server.serve_forever()
    except Exception as e:
        logger.error(f"خطأ في خادم HTTP: {e}")


# ====================================================================
# مهمة التنظيف الدورية
# ====================================================================
async def periodic_cleanup(context: ContextTypes.DEFAULT_TYPE):
    """تنظيف دوري للملفات القديمة كل ساعة"""
    logger.info("بدء التنظيف الدوري للملفات...")
    await asyncio.to_thread(cleanup_old_files, 2)
    logger.info("اكتمل التنظيف الدوري.")


# ====================================================================
# نقطة الدخول الرئيسية
# ====================================================================
def main():
    """نقطة الدخول الرئيسية للبوت"""
    logger.info("=" * 50)
    logger.info("بدء تشغيل بوت تحميل الفيديوهات...")
    logger.info("=" * 50)

    # ===== بدء خادم HTTP للحفاظ على البوت مستيقظاً (Render, Heroku, etc) =====
    render_port = int(os.getenv("PORT", "10000"))
    keep_alive_thread = threading.Thread(
        target=start_keep_alive_server,
        args=(render_port,),
        daemon=True,  # ينتهي تلقائياً عند إغلاق البرنامج
    )
    keep_alive_thread.start()
    logger.info(f"🚀 خادم Keep-Alive بدأ على المنفذ {render_port}")

    # بناء التطبيق
    app = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .concurrent_updates(True)  # السماح بمعالجة رسائل متعددة في وقت واحد
        .read_timeout(30)
        .write_timeout(30)
        .connect_timeout(15)
        .pool_timeout(15)
        .build()
    )

    # تسجيل معالجات الأوامر
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about_command))
    app.add_handler(CommandHandler("stats", stats_command))

    # معالج الرسائل النصية (الروابط)
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_url_message,
        )
    )

    # معالج أزرار لوحة المفاتيح
    app.add_handler(CallbackQueryHandler(handle_callback_query))

    # معالج الأخطاء
    app.add_error_handler(error_handler)

    # جدولة التنظيف الدوري (كل ساعة)
    if app.job_queue:
        app.job_queue.run_repeating(
            periodic_cleanup,
            interval=3600,
            first=3600,
        )

    # تعيين أوامر البوت
    async def post_init(application: Application):
        await application.bot.set_my_commands([
            BotCommand("start", "بدء استخدام البوت"),
            BotCommand("help", "عرض دليل الاستخدام"),
            BotCommand("about", "معلومات عن البوت"),
            BotCommand("stats", "إحصائيات البوت (للمشرف)"),
        ])
        logger.info("تم تعيين أوامر البوت.")

    app.post_init = post_init

    # تشغيل البوت
    logger.info("البوت يعمل الآن! اضغط Ctrl+C للإيقاف.")

    # استخدام polling (الأنسب للاستضافات المجانية)
    app.run_polling(
        drop_pending_updates=True,  # تجاهل الرسائل المتراكمة قبل التشغيل
        allowed_updates=[
            "message",
            "callback_query",
            "edited_message",
        ],
    )


if __name__ == "__main__":
    main()
