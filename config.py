"""
Configuration settings for Telegram Study Assistant
"""
import os
from datetime import time as dtime

# Bot configuration
BOT_TOKEN = os.getenv("BOT_TOKEN", "8233922547:AAFCDwA4wxp3ffgfIZ9jQYw-XPKckrVLltk")

# Database configuration
DB_PATH = "data.db"

# Timezone configuration for Vietnam (UTC+7)
# 08:00 VN = 01:00 UTC
# 20:00 VN = 13:00 UTC
MORNING_HOUR_UTC = 1
NIGHT_HOUR_UTC = 13

# Scheduling times
DAILY_REMINDER_TIME = dtime(hour=MORNING_HOUR_UTC, minute=0)
NIGHTLY_QUIZ_TIME = dtime(hour=NIGHT_HOUR_UTC, minute=0)

# Bot settings
MAX_PLAN_DAYS = 365
MIN_WORDS_PER_DAY = 1
MAX_CONTENT_DISPLAY_LENGTH = 60
QUIZ_OPTIONS_COUNT = 4

# Logging configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'