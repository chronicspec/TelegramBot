"""
Application initializer for Telegram Study Assistant
Contains all initialization and setup functions
"""
import asyncio
import logging
import sys
import signal
import os
from datetime import time as dtime
from pathlib import Path

from telegram import Update, BotCommand
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from telegram.error import NetworkError, TelegramError

from config import (
    BOT_TOKEN, DB_PATH, DAILY_REMINDER_TIME, NIGHTLY_QUIZ_TIME,
    LOG_LEVEL, LOG_FORMAT
)
from database import Database
from bot_handlers import StudyBotHandlers
from scheduler import (
    send_daily_checklist, send_nightly_quiz, send_weekly_summary,
    cleanup_old_data, send_reminder_to_inactive_users, send_motivation_message
)

logger = logging.getLogger(__name__)


def setup_logging():
    """Setup comprehensive logging configuration"""
    # Ensure logs directory exists
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Create file handlers
    file_handler = logging.FileHandler(log_dir / 'bot.log', encoding='utf-8')
    error_handler = logging.FileHandler(log_dir / 'error.log', encoding='utf-8')
    console_handler = logging.StreamHandler(sys.stdout)
    
    # Set levels for handlers
    file_handler.setLevel(getattr(logging, LOG_LEVEL))
    error_handler.setLevel(logging.ERROR)
    console_handler.setLevel(getattr(logging, LOG_LEVEL))
    
    # Create formatter
    formatter = logging.Formatter(LOG_FORMAT)
    file_handler.setFormatter(formatter)
    error_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, LOG_LEVEL))
    root_logger.addHandler(file_handler)
    root_logger.addHandler(error_handler)
    root_logger.addHandler(console_handler)
    
    # Set specific log levels for external libraries
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('telegram').setLevel(logging.WARNING)
    logging.getLogger('apscheduler').setLevel(logging.WARNING)
    
    logger.info("✅ Logging setup completed")


def validate_environment():
    """Validate required environment variables and configurations"""
    logger.info("🔍 Validating environment...")
    
    # Check BOT_TOKEN
    if not BOT_TOKEN or BOT_TOKEN == "your_telegram_bot_token_here":
        logger.error("❌ BOT_TOKEN not configured properly")
        logger.error("Please set BOT_TOKEN environment variable or update config.py")
        return False
    
    # Validate BOT_TOKEN format (basic check)
    if not BOT_TOKEN.count(':') == 1:
        logger.error("❌ BOT_TOKEN format appears invalid")
        return False
    
    # Check database path
    db_dir = Path(DB_PATH).parent
    if not db_dir.exists():
        try:
            db_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"✅ Created database directory: {db_dir}")
        except Exception as e:
            logger.error(f"❌ Cannot create database directory: {e}")
            return False
    
    # Check write permissions
    try:
        test_file = db_dir / ".write_test"
        test_file.write_text("test")
        test_file.unlink()
        logger.info("✅ Database directory is writable")
    except Exception as e:
        logger.error(f"❌ Database directory not writable: {e}")
        return False
    
    logger.info("✅ Environment validation passed")
    return True


def setup_signal_handlers(application):
    """Setup signal handlers for graceful shutdown"""
    def signal_handler(sig, frame):
        logger.info(f"🛑 Received signal {sig}, initiating graceful shutdown...")
        
        if application:
            # Create new event loop for shutdown if needed
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            # Schedule shutdown
            if not loop.is_running():
                loop.run_until_complete(shutdown_application(application))
            else:
                # If loop is running, create task
                asyncio.create_task(shutdown_application(application))
        
        sys.exit(0)
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    if hasattr(signal, 'SIGHUP'):  # Not available on Windows
        signal.signal(signal.SIGHUP, signal_handler)
    
    logger.info("✅ Signal handlers registered")


async def shutdown_application(application):
    """Gracefully shutdown the application"""
    try:
        logger.info("🔄 Shutting down application...")
        
        if application.updater and application.updater.running:
            await application.updater.stop()
            
        if application.running:
            await application.stop()
            
        await application.shutdown()
        logger.info("✅ Application shutdown completed")
        
    except Exception as e:
        logger.error(f"❌ Error during shutdown: {e}")


async def setup_bot_commands(app: Application):
    """Setup bot commands menu"""
    logger.info("📝 Setting up bot commands menu...")
    
    commands = [
        BotCommand("start", "🚀 Bắt đầu sử dụng bot"),
        BotCommand("help", "📖 Xem hướng dẫn chi tiết"),
        BotCommand("setplan", "📅 Tạo kế hoạch học tập"),
        BotCommand("today", "📋 Xem tasks hôm nay"),
        BotCommand("addtask", "➕ Thêm task tùy chỉnh"),
        BotCommand("done", "✅ Đánh dấu task hoàn thành"),
        BotCommand("progress", "📊 Xem tiến độ học tập"),
        BotCommand("stats", "📈 Thống kê chi tiết"),
        BotCommand("quizstats", "🧠 Thống kê quiz"),
        BotCommand("types", "📝 Xem các loại task"),
        BotCommand("reset", "🔄 Reset dữ liệu")
    ]
    
    try:
        await app.bot.set_my_commands(commands)
        logger.info("✅ Bot commands menu updated")
    except Exception as e:
        logger.warning(f"⚠️ Failed to set bot commands: {e}")


def register_handlers(app: Application, bot_handlers: StudyBotHandlers):
    """Register all bot handlers"""
    logger.info("📝 Registering command handlers...")
    
    # Basic commands
    app.add_handler(CommandHandler("start", bot_handlers.start_command))
    app.add_handler(CommandHandler("help", bot_handlers.help_command))
    
    # Study plan commands  
    app.add_handler(CommandHandler("setplan", bot_handlers.setplan_command))
    app.add_handler(CommandHandler("today", bot_handlers.today_command))
    app.add_handler(CommandHandler("addtask", bot_handlers.addtask_command))
    app.add_handler(CommandHandler("done", bot_handlers.done_command))
    
    # Statistics and progress commands
    app.add_handler(CommandHandler("progress", bot_handlers.progress_command))
    app.add_handler(CommandHandler("stats", bot_handlers.stats_command))
    app.add_handler(CommandHandler("quizstats", bot_handlers.quiz_stats_command))
    
    # Utility commands
    app.add_handler(CommandHandler("types", bot_handlers.list_types_command))
    app.add_handler(CommandHandler("reset", bot_handlers.reset_command))
    
    # Message handler for quiz answers and general text
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND, 
            bot_handlers.handle_quiz_answer
        )
    )
    
    logger.info("✅ Command handlers registered")


async def setup_error_handler(app: Application):
    """Setup comprehensive error handler"""
    async def error_handler(update: object, context) -> None:
        """Log errors and handle them gracefully"""
        
        # Log the error
        logger.error(f"Exception while handling update {update}: {context.error}")
        
        # Try to notify user about error (if possible)
        if isinstance(update, Update) and update.effective_message:
            try:
                error_messages = [
                    "😅 Oops! Có lỗi xảy ra. Vui lòng thử lại sau.",
                    "🤖 Bot đang gặp sự cố nhỏ. Hãy thử lại nhé!",
                    "⚠️ Đã xảy ra lỗi. Vui lòng liên hệ admin nếu lỗi tiếp tục."
                ]
                
                import random
                error_msg = random.choice(error_messages)
                
                await update.effective_message.reply_text(error_msg)
                
            except Exception as e:
                logger.error(f"Failed to send error message to user: {e}")
        
        # Handle specific error types
        if isinstance(context.error, NetworkError):
            logger.error("Network error occurred - bot may be temporarily unavailable")
        elif isinstance(context.error, TelegramError):
            logger.error(f"Telegram API error: {context.error}")
    
    app.add_error_handler(error_handler)
    logger.info("✅ Error handler registered")


async def initialize_bot():
    """Initialize bot with comprehensive setup"""
    logger.info("🔧 Initializing Telegram bot...")
    
    try:
        # Create application with correct timeout settings
        app = (
            Application.builder()
            .token(BOT_TOKEN)
            .concurrent_updates(True)  # Enable concurrent update processing
            .connection_pool_size(8)   # Optimize connection pool
            .get_updates_read_timeout(20)
            .get_updates_write_timeout(20)
            .get_updates_connect_timeout(20)
            .build()
        )
        
        logger.info("✅ Telegram application created")
        
        # Test bot connection
        bot_info = await app.bot.get_me()
        logger.info(f"✅ Bot connected: @{bot_info.username} ({bot_info.first_name})")
        
        return app
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize bot: {e}")
        raise


def initialize_database():
    """Initialize database with error handling"""
    
    logger.info("🗄️ Initializing database...")
    try:
        db = Database(DB_PATH)
        logger.info(f"✅ Database initialized: {DB_PATH}")
        return db
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise