"""
لوحات المفاتيح التفاعلية (Inline Keyboards) للبوت
"""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from config import QUALITY_OPTIONS
from ui_messages import (
    BTN_QUALITY_BEST,
    BTN_QUALITY_1080,
    BTN_QUALITY_720,
    BTN_QUALITY_480,
    BTN_QUALITY_360,
    BTN_EXTRACT_AUDIO,
    BTN_CANCEL,
)


# خريطة بين نص الزر والقيمة المستخدمة في callback_data
QUALITY_BUTTONS_MAP = {
    BTN_QUALITY_BEST: "best",
    BTN_QUALITY_1080: "1080",
    BTN_QUALITY_720: "720",
    BTN_QUALITY_480: "480",
    BTN_QUALITY_360: "360",
}

# خريطة عكسية: من القيمة إلى نص الزر
QUALITY_VALUE_TO_TEXT = {v: k for k, v in QUALITY_BUTTONS_MAP.items()}


def get_quality_keyboard(url_hash: str) -> InlineKeyboardMarkup:
    """
    إنشاء لوحة مفاتيح اختيار الجودة

    Args:
        url_hash: معرف فريد للرابط (للتمييز بين الطلبات)

    Returns:
        InlineKeyboardMarkup مع أزرار الجودة واستخراج الصوت
    """
    keyboard = [
        # الصف الأول: أفضل جودة + 1080p
        [
            InlineKeyboardButton(BTN_QUALITY_BEST, callback_data=f"q:{url_hash}:best"),
            InlineKeyboardButton(BTN_QUALITY_1080, callback_data=f"q:{url_hash}:1080"),
        ],
        # الصف الثاني: 720p + 480p
        [
            InlineKeyboardButton(BTN_QUALITY_720, callback_data=f"q:{url_hash}:720"),
            InlineKeyboardButton(BTN_QUALITY_480, callback_data=f"q:{url_hash}:480"),
        ],
        # الصف الثالث: 360p
        [
            InlineKeyboardButton(BTN_QUALITY_360, callback_data=f"q:{url_hash}:360"),
        ],
        # الصف الرابع: استخراج الصوت
        [
            InlineKeyboardButton(BTN_EXTRACT_AUDIO, callback_data=f"a:{url_hash}:mp3"),
        ],
        # الصف الأخير: إلغاء
        [
            InlineKeyboardButton(BTN_CANCEL, callback_data=f"c:{url_hash}:cancel"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_cancel_keyboard(url_hash: str) -> InlineKeyboardMarkup:
    """لوحة مفاتيح تحتوي على زر الإلغاء فقط"""
    keyboard = [
        [InlineKeyboardButton(BTN_CANCEL, callback_data=f"c:{url_hash}:cancel")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """لوحة المفاتيح الرئيسية (اختيارية - للأوامر)"""
    keyboard = [
        [
            InlineKeyboardButton("📚 كيفية الاستخدام", callback_data="help"),
            InlineKeyboardButton("ℹ️ عن البوت", callback_data="about"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def parse_callback(callback_data: str) -> tuple:
    """
    تحليل بيانات الـ callback

    Args:
        callback_data: النص المضغوط (مثل "q:abc123:720")

    Returns:
        tuple: (النوع, المعرف, القيمة)
        النوع: 'q' للجودة، 'a' للصوت، 'c' للإلغاء
    """
    parts = callback_data.split(":", 2)
    if len(parts) != 3:
        return ("", "", "")
    return (parts[0], parts[1], parts[2])
