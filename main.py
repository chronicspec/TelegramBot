#!/usr/bin/env python3
"""
Telegram Study Assistant - Main Application
Entry point for the bot application

Features:
- Complete study plan management
- Automated daily reminders and quizzes
- Progress tracking and statistics
- Multilingual support (Vietnamese/Japanese)
- Robust error handling and logging
- Production-ready deployment

Author: AI Assistant
Version: 1.0.0
"""
import asyncio
import logging
import sys
from pathlib import Path

# Import our modules
from app_initializer import (
    setup_logging, validate_environment, setup_signal_handlers,
    setup_bot_commands, register_handlers, setup_error_handler,
    initialize_bot, initialize_database, shutdown_application
)
from job_scheduler import setup_scheduled_jobs, print_schedule_summary
from bot_handlers import StudyBotHandlers

# Global variables
application = None
logger = logging.getLogger(__name__)


def print_startup_banner():
    """Print startup banner with bot information"""
    
    banner = """
    ╔══════════════════════════════════════════════╗
    ║          🎌 TELEGRAM STUDY ASSISTANT         ║
    ║              Japanese Learning Bot           ║
    ╠══════════════════════════════════════════════╣
    ║  📚 Study Plan Management                    ║
    ║  🤖 Automated Reminders & Quizzes          ║ 
    ║  📊 Progress Tracking & Statistics          ║
    ║  🇻🇳 Vietnamese/Japanese Support            ║
    ╚══════════════════════════════════════════════╝
    """
    
    print(banner)
    logger.info("🎌 Telegram Study Assistant - Starting Up...")


def check_python_version():
    """Check if Python version is compatible"""
    
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        print(f"Current version: {sys.version}")
        sys.exit(1)
    
    logger.info(f"✅ Python version: {sys.version.split()[0]}")


def print_startup_info():
    """Print startup information and file locations"""
    
    current_dir = Path.cwd()
    
    logger.info("📁 Application Information:")
    logger.info(f"   Working Directory: {current_dir}")
    logger.info(f"   Python Executable: {sys.executable}")
    logger.info(f"   Log Directory: {current_dir / 'logs'}")
    logger.info(f"   Database Path: {current_dir / 'data.db'}")


async def main_async():
    """Main async function with comprehensive error handling"""
    
    global application
    
    try:
        # Print banner
        print_startup_banner()
        
        # Check Python version
        check_python_version()
        
        # Setup logging first
        setup_logging()
        
        # Print startup info
        print_startup_info()
        
        # Validate environment
        if not validate_environment():
            logger.error("❌ Environment validation failed")
            sys.exit(1)
        
        # Initialize database
        db = initialize_database()
        
        # Initialize bot
        application = await initialize_bot()
        
        # Setup signal handlers
        setup_signal_handlers(application)
        
        # Setup bot commands menu
        await setup_bot_commands(application)
        
        # Initialize bot handlers
        logger.info("🤖 Initializing bot handlers...")
        bot_handlers = StudyBotHandlers(db)
        logger.info("✅ Bot handlers initialized")
        
        # Register handlers
        register_handlers(application, bot_handlers)
        
        # Setup error handler
        await setup_error_handler(application)
        
        # Setup scheduled jobs
        jobs_ok = setup_scheduled_jobs(application)
        if not jobs_ok:
            logger.warning("⚠️ Some critical scheduled jobs failed to initialize")
            # You may want to decide whether to continue or not
        
        # Print schedule summary
        print_schedule_summary()
        
        # Initialize the application
        logger.info("🔧 Initializing application components...")
        await application.initialize()
        await application.start()
        
        logger.info("🚀 Starting bot polling...")
        logger.info("Bot is ready to receive messages!")
        logger.info("Press Ctrl+C to stop the bot gracefully")
        
        # Start polling with correct parameters
        await application.updater.start_polling(
            allowed_updates=['message', 'callback_query', 'inline_query'],
            drop_pending_updates=True
        )
        
        logger.info("Bot is now running and processing updates...")
        
        # Keep the application running until interrupted
        try:
            while True:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            logger.info("Application cancelled")
        
    except KeyboardInterrupt:
        logger.info("🛑 Shutdown requested by user (Ctrl+C)")
    except Exception as e:
        logger.error(f"❌ Fatal error in main application: {e}")
        logger.exception("Exception details:")
        raise
    finally:
        # Cleanup
        if application:
            logger.info("🔄 Performing graceful shutdown...")
            try:
                await shutdown_application(application)
            except Exception as e:
                logger.error(f"Error during shutdown: {e}")
        
        logger.info("👋 Bot has been shut down. Goodbye!")


def main():
    """Main entry point with comprehensive error handling"""
    
    return_code = 0
    
    try:
        # Run the async main function
        asyncio.run(main_async())
        
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
        return_code = 0
        
    except SystemExit as e:
        return_code = e.code
        
    except Exception as e:
        print(f"❌ Critical error: {e}")
        
        # Try to log the error if logging is set up
        try:
            logger.error(f"Critical application error: {e}")
            logger.exception("Exception details:")
        except:
            pass  # Logging might not be set up yet
        
        return_code = 1
    
    finally:
        # Final cleanup
        try:
            # Close any remaining async resources
            loop = asyncio.get_event_loop()
            if not loop.is_closed():
                pending = asyncio.all_tasks(loop)
                if pending:
                    logger.info(f"Cancelling {len(pending)} pending tasks...")
                    for task in pending:
                        task.cancel()
        except:
            pass
    
    sys.exit(return_code)


if __name__ == "__main__":
    main()