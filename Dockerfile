# Dockerfile لبوت تحميل الفيديوهات
# يدعم النشر على أي بيئة تدعم Docker

FROM python:3.11-slim

# تعيين مجلد العمل
WORKDIR /app

# تثبيت الحزم النظامية المطلوبة
# ffmpeg: لتحويل الفيديو ودمج الصوت
# ca-certificates: للاتصالات HTTPS
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

# نسخ ملف المتطلبات وتثبيتها
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# نسخ باقي ملفات المشروع
COPY . .

# إنشاء المجلدات اللازمة
RUN mkdir -p downloads logs

# تعيين متغيرات البيئة الافتراضية
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV LOG_LEVEL=INFO

# تشغيل البوت
CMD ["python", "bot.py"]
