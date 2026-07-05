"""
وحدة تحميل الفيديوهات باستخدام yt-dlp
تدعم أكثر من 1000 موقع بما فيها:
YouTube, TikTok, Instagram, Twitter/X, Facebook, وغيرها
"""
import os
import re
import time
import logging
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, AsyncGenerator
from dataclasses import dataclass, field

import yt_dlp

from config import (
    DOWNLOAD_DIR,
    YDL_BASE_OPTS,
    FFMPEG_PATH,
    MAX_RETRIES,
    DOWNLOAD_TIMEOUT,
    logger,
)

# ضبط سجل yt-dlp ليكون هادئاً (دعم الإصدارات الحديثة والقديمة)
try:
    # الإصدارات الحديثة تستخدم before=...
    yt_dlp.utils.bug_reports_message = lambda before='', after='': ''
except TypeError:
    # الإصدارات القديمة لا تستخدم arguments
    yt_dlp.utils.bug_reports_message = lambda: ''


@dataclass
class VideoInfo:
    """بيانات الفيديو المستخرجة"""
    url: str
    title: str
    duration: int = 0  # بالثواني
    uploader: str = ""
    view_count: int = 0
    platform: str = ""
    thumbnail: str = ""
    filesize_approx: int = 0  # الحجم التقريبي بالبايت
    formats: list = field(default_factory=list)

    @property
    def duration_str(self) -> str:
        """تحويل المدة إلى نص منسق (س:د:ث)"""
        if not self.duration:
            return "غير معروفة"
        hours = self.duration // 3600
        minutes = (self.duration % 3600) // 60
        seconds = self.duration % 60
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes}:{seconds:02d}"

    @property
    def view_count_str(self) -> str:
        """تنسيق عدد المشاهدات"""
        if not self.view_count:
            return "غير معروفة"
        if self.view_count >= 1_000_000:
            return f"{self.view_count / 1_000_000:.1f} مليون"
        if self.view_count >= 1_000:
            return f"{self.view_count / 1_000:.1f} ألف"
        return str(self.view_count)


@dataclass
class DownloadResult:
    """نتيجة عملية التحميل"""
    success: bool
    file_path: str = ""
    file_size: int = 0
    file_type: str = "video"  # video أو audio
    title: str = ""
    error: str = ""
    duration: float = 0  # مدة التحميل بالثواني


def is_valid_url(url: str) -> bool:
    """التحقق من صحة الرابط"""
    url = url.strip()
    # نمط محسّن للتحقق من الروابط
    pattern = re.compile(
        r"^https?://"  # http:// أو https://
        r"(?:www\.)?"  # www. اختياري
        r"[a-zA-Z0-9]"  # يجب أن يبدأ النطاق بحرف/رقم
        r"[a-zA-Z0-9\-_.]*"  # باقي اسم النطاق
        r"\."  # النقطة قبل الامتداد
        r"[a-zA-Z]{2,}"  # امتداد النطاق (com, org, net, ...)
        r"(?::\d+)?"  # منفذ اختياري
        r"(?:/[^\s]*)?$",  # المسار (اختياري)
        re.IGNORECASE,
    )
    return bool(pattern.match(url))


def sanitize_filename(filename: str, max_length: int = 80) -> str:
    """تنظيف اسم الملف من الرموز غير المسموحة"""
    # إزالة الرموز غير المسموحة في أنظمة الملفات
    filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", filename)
    # استبدال المسافات المتعددة بمسافة واحدة
    filename = re.sub(r"\s+", " ", filename).strip()
    # اقتطاع الاسم إذا كان طويلاً
    if len(filename) > max_length:
        filename = filename[:max_length].rsplit(" ", 0)[0]
    return filename or "video"


class DownloadProgress:
    """تتبع تقدم التحميل"""
    def __init__(self):
        self.percentage = 0.0
        self.downloaded_bytes = 0
        self.total_bytes = 0
        self.speed = 0
        self.eta = 0
        self.status = "idle"
        self.last_update = 0
        self.callback = None

    def hook(self, d: Dict[str, Any]):
        """yt-dlp progress hook"""
        if d["status"] == "downloading":
            self.status = "downloading"
            self.downloaded_bytes = d.get("downloaded_bytes", 0) or 0
            self.total_bytes = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            if self.total_bytes > 0:
                self.percentage = (self.downloaded_bytes / self.total_bytes) * 100
            self.speed = d.get("speed", 0) or 0
            self.eta = d.get("eta", 0) or 0
            self.last_update = time.time()
        elif d["status"] == "finished":
            self.status = "finished"
            self.percentage = 100.0
            self.last_update = time.time()

    def format_size(self, bytes_val: int) -> str:
        """تنسيق الحجم بصيغة مقروءة"""
        if not bytes_val:
            return "0 B"
        for unit in ["B", "KB", "MB", "GB"]:
            if bytes_val < 1024:
                return f"{bytes_val:.1f} {unit}"
            bytes_val /= 1024
        return f"{bytes_val:.1f} TB"

    def format_speed(self, speed: float) -> str:
        """تنسيق السرعة"""
        if not speed:
            return "غير معروفة"
        return f"{self.format_size(int(speed))}/ث"

    def format_eta(self, eta: float) -> str:
        """تنسيق الوقت المتبقي"""
        if not eta:
            return "غير معروف"
        if eta < 60:
            return f"{int(eta)} ثانية"
        minutes = int(eta // 60)
        seconds = int(eta % 60)
        return f"{minutes}:{seconds:02d}"


async def extract_video_info(url: str) -> Optional[VideoInfo]:
    """
    استخراج معلومات الفيديو دون تحميله

    Args:
        url: رابط الفيديو

    Returns:
        VideoInfo أو None في حالة الفشل
    """
    opts = {
        **YDL_BASE_OPTS,
        "skip_download": True,
        "extract_flat": False,
    }

    def _extract():
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(url, download=False)

    try:
        # تشغيل yt-dlp في thread منفصل لعدم حظر الـ event loop
        info = await asyncio.to_thread(_extract)
        if not info:
            return None

        # استخراج البيانات
        return VideoInfo(
            url=url,
            title=info.get("title", "بدون عنوان"),
            duration=info.get("duration", 0) or 0,
            uploader=info.get("uploader") or info.get("channel") or "غير معروف",
            view_count=info.get("view_count", 0) or 0,
            platform=info.get("extractor_key", "").replace("Extractor", ""),
            thumbnail=info.get("thumbnail", ""),
            formats=info.get("formats", []),
        )
    except yt_dlp.utils.DownloadError as e:
        logger.error(f"خطأ في استخراج معلومات الفيديو: {e}")
        return None
    except Exception as e:
        logger.error(f"خطأ غير متوقع: {e}", exc_info=True)
        return None


def _build_video_format_selector(quality: str) -> str:
    """
    بناء format selector للفيديو حسب الجودة المطلوبة

    Args:
        quality: 'best', '1080', '720', '480', '360'

    Returns:
        yt-dlp format selector string
    """
    if quality == "best":
        return "bestvideo+bestaudio/best"

    height = quality
    return (
        f"bestvideo[height<={height}]+bestaudio/"
        f"best[height<={height}]/"
        f"best[height<=?{height}]"
    )


def _build_audio_format_selector() -> str:
    """بناء format selector للصوت فقط"""
    return "bestaudio/best"


async def download_video(
    url: str,
    quality: str,
    progress: DownloadProgress,
    output_path: Optional[str] = None,
) -> DownloadResult:
    """
    تحميل الفيديو بالجودة المحددة

    Args:
        url: رابط الفيديو
        quality: الجودة المطلوبة (best/1080/720/480/360)
        progress: كائن تتبع التقدم
        output_path: مسار الإخراج (اختياري)

    Returns:
        DownloadResult
    """
    start_time = time.time()

    # تحديد مسار الإخراج
    if not output_path:
        output_path = str(DOWNLOAD_DIR / "%(title).80s.%(ext)s")

    # إعدادات التحميل
    format_selector = _build_video_format_selector(quality)

    opts = {
        **YDL_BASE_OPTS,
        "format": format_selector,
        "outtmpl": output_path,
        "merge_output_format": "mp4",  # دمج في mp4 دائماً
        "progress_hooks": [progress.hook],
        "ffmpeg_location": FFMPEG_PATH,
        "postprocessors": [
            {
                "key": "FFmpegVideoConvertor",
                "preferedformat": "mp4",
            }
        ],
    }

    def _download():
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.download([url])

    try:
        await asyncio.to_thread(_download)

        # البحث عن الملف الناتج
        downloaded_files = list(DOWNLOAD_DIR.glob("*.mp4"))
        if not downloaded_files:
            # البحث عن أي ملف
            downloaded_files = list(DOWNLOAD_DIR.iterdir())

        if not downloaded_files:
            return DownloadResult(
                success=False,
                error="لم يتم العثور على الملف بعد التحميل",
            )

        # أخذ أحدث ملف
        latest_file = max(downloaded_files, key=lambda f: f.stat().st_mtime)
        file_size = latest_file.stat().st_size

        return DownloadResult(
            success=True,
            file_path=str(latest_file),
            file_size=file_size,
            file_type="video",
            title=latest_file.stem,
            duration=time.time() - start_time,
        )
    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        logger.error(f"خطأ في تحميل الفيديو: {error_msg}")
        return DownloadResult(
            success=False,
            error=error_msg,
            duration=time.time() - start_time,
        )
    except Exception as e:
        logger.error(f"خطأ غير متوقع أثناء التحميل: {e}", exc_info=True)
        return DownloadResult(
            success=False,
            error=str(e),
            duration=time.time() - start_time,
        )


async def download_audio(
    url: str,
    progress: DownloadProgress,
    output_path: Optional[str] = None,
) -> DownloadResult:
    """
    تحميل الصوت فقط (MP3) من الفيديو

    Args:
        url: رابط الفيديو
        progress: كائن تتبع التقدم
        output_path: مسار الإخراج (اختياري)

    Returns:
        DownloadResult
    """
    start_time = time.time()

    if not output_path:
        output_path = str(DOWNLOAD_DIR / "%(title).80s.%(ext)s")

    format_selector = _build_audio_format_selector()

    opts = {
        **YDL_BASE_OPTS,
        "format": format_selector,
        "outtmpl": output_path,
        "progress_hooks": [progress.hook],
        "ffmpeg_location": FFMPEG_PATH,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",  # 192 kbps
            },
            {
                "key": "FFmpegMetadata",
            },
        ],
    }

    def _download():
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.download([url])

    try:
        await asyncio.to_thread(_download)

        # البحث عن ملف MP3
        downloaded_files = list(DOWNLOAD_DIR.glob("*.mp3"))
        if not downloaded_files:
            downloaded_files = list(DOWNLOAD_DIR.iterdir())

        if not downloaded_files:
            return DownloadResult(
                success=False,
                error="لم يتم العثور على الملف الصوتي بعد التحميل",
            )

        latest_file = max(downloaded_files, key=lambda f: f.stat().st_mtime)
        file_size = latest_file.stat().st_size

        return DownloadResult(
            success=True,
            file_path=str(latest_file),
            file_size=file_size,
            file_type="audio",
            title=latest_file.stem,
            duration=time.time() - start_time,
        )
    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        logger.error(f"خطأ في تحميل الصوت: {error_msg}")
        return DownloadResult(
            success=False,
            error=error_msg,
            duration=time.time() - start_time,
        )
    except Exception as e:
        logger.error(f"خطأ غير متوقع أثناء تحميل الصوت: {e}", exc_info=True)
        return DownloadResult(
            success=False,
            error=str(e),
            duration=time.time() - start_time,
        )


def cleanup_file(file_path: str):
    """حذف ملف مؤقت بأمان"""
    try:
        path = Path(file_path)
        if path.exists():
            path.unlink()
            logger.info(f"تم حذف الملف: {path.name}")
    except Exception as e:
        logger.warning(f"تعذر حذف الملف {file_path}: {e}")


def cleanup_old_files(max_age_hours: int = 1):
    """حذف الملفات الأقدم من عدد ساعات محدد"""
    try:
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600

        for file_path in DOWNLOAD_DIR.iterdir():
            if file_path.is_file():
                file_age = current_time - file_path.stat().st_mtime
                if file_age > max_age_seconds:
                    file_path.unlink()
                    logger.info(f"حذف ملف قديم: {file_path.name}")
    except Exception as e:
        logger.warning(f"خطأ أثناء تنظيف الملفات القديمة: {e}")


def format_file_size(size_bytes: int) -> str:
    """تنسيق حجم الملف بصيغة مقروءة"""
    if not size_bytes:
        return "0 B"
    size = float(size_bytes)
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
