"""
Scheduled tasks for Telegram Study Assistant
"""
import logging
from datetime import date
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from database import Database
from quiz_generator import QuizGenerator
from constants import BOT_MESSAGES
from utils import (
    format_daily_checklist_header, format_daily_checklist_footer,
    format_quiz_message, group_tasks_by_type, get_task_emoji
)
from config import DB_PATH

logger = logging.getLogger(__name__)


async def send_daily_checklist(context: ContextTypes.DEFAULT_TYPE):
    """Send daily task checklist to all users"""
    db = Database(DB_PATH)
    users = db.get_all_users()
    today = date.today()
    
    logger.info(f"Sending daily checklist to {len(users)} users")
    
    for user_id, chat_id, first_name in users:
        try:
            tasks = db.get_tasks_for_date(user_id, today)
            
            if not tasks:
                # No tasks today
                text = (
                    f"🌅 **Chào buổi sáng {first_name}!**\n\n"
                    f"📅 Hôm nay ({today.strftime('%d/%m/%Y')}) không có task nào được lên lịch.\n\n"
                    "💡 Bạn có thể thêm task tùy chỉnh với `/addtask`"
                )
            else:
                # Format tasks for display
                completed = sum(1 for _, _, _, done in tasks if done)
                total = len(tasks)
                
                text_lines = [
                    format_daily_checklist_header(first_name, today)
                ]
                
                # Group tasks by type for better display
                task_groups = group_tasks_by_type(tasks)
                
                for task_type, type_tasks in task_groups.items():
                    emoji = get_task_emoji(task_type)
                    for task_id, content, done in type_tasks:
                        status = "✅" if done else "⬜"
                        
                        # Format content based on type
                        if task_type == 'vocab' and ',' in content:
                            word_count = len([w for w in content.split(',') if w.strip()])
                            display = f"{word_count} từ vựng mới"
                        else:
                            display = content[:50] + "..." if len(content) > 50 else content
                        
                        text_lines.append(f"{status} `{task_id}.` {emoji} {display}")
                
                text_lines.append(format_daily_checklist_footer(completed, total))
                text = '\n'.join(text_lines)
            
            await context.bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode=ParseMode.MARKDOWN
            )
            logger.debug(f"Daily checklist sent to user {user_id}")
            
        except Exception as e:
            logger.error(f"Error sending daily checklist to user {user_id}: {e}")


async def send_nightly_quiz(context: ContextTypes.DEFAULT_TYPE):
    """Send nightly vocabulary quiz to all users"""
    db = Database(DB_PATH)
    quiz_generator = QuizGenerator(db)
    users = db.get_all_users()
    
    logger.info(f"Sending nightly quiz to {len(users)} users")
    
    for user_id, chat_id, first_name in users:
        try:
            quiz = quiz_generator.generate_quiz_for_user(user_id)
            
            if not quiz:
                # No vocabulary to quiz
                text = BOT_MESSAGES['no_quiz'].format(name=first_name)
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    parse_mode=ParseMode.MARKDOWN
                )
                continue
            
            # Create quiz message
            text = format_quiz_message(first_name, quiz['question'], quiz['options'])
            
            # Store quiz in bot data for answer handling
            if 'quiz_data' not in context.bot_data:
                context.bot_data['quiz_data'] = {}
            context.bot_data['quiz_data'][str(chat_id)] = quiz
            
            await context.bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode=ParseMode.MARKDOWN
            )
            logger.debug(f"Nightly quiz sent to user {user_id}")
            
        except Exception as e:
            logger.error(f"Error sending nightly quiz to user {user_id}: {e}")


async def send_weekly_summary(context: ContextTypes.DEFAULT_TYPE):
    """Send weekly progress summary (optional feature)"""
    db = Database(DB_PATH)
    users = db.get_all_users()
    
    logger.info(f"Sending weekly summary to {len(users)} users")
    
    for user_id, chat_id, first_name in users:
        try:
            stats = db.get_user_stats(user_id)
            
            if not stats or stats['total_tasks'] == 0:
                continue
            
            # Create weekly summary
            text_lines = [
                f"📊 **Tóm tắt tuần cho {first_name}**\n",
                f"✅ Hoàn thành: {stats['completed_tasks']}/{stats['total_tasks']} tasks",
                f"📈 Tỷ lệ: {stats['completion_rate']:.1f}%",
                f"🔥 Streak: {stats['current_streak']} ngày"
            ]
            
            if stats['total_quizzes'] > 0:
                text_lines.append(f"🧠 Quiz: {stats['quiz_accuracy']:.1f}% đúng ({stats['total_quizzes']} quiz)")
            
            text_lines.extend([
                "\n💪 Tiếp tục cố gắng tuần tới!",
                "📚 Gõ `/today` để xem tasks hôm nay"
            ])
            
            await context.bot.send_message(
                chat_id=chat_id,
                text='\n'.join(text_lines),
                parse_mode=ParseMode.MARKDOWN
            )
            logger.debug(f"Weekly summary sent to user {user_id}")
            
        except Exception as e:
            logger.error(f"Error sending weekly summary to user {user_id}: {e}")


async def cleanup_old_data(context: ContextTypes.DEFAULT_TYPE):
    """Clean up old quiz results and completed tasks (optional maintenance)"""
    try:
        db = Database(DB_PATH)
        conn = db.get_connection()
        c = conn.cursor()
        
        # Keep only last 1000 quiz results per user
        c.execute("""
        DELETE FROM quiz_results 
        WHERE id NOT IN (
            SELECT id FROM quiz_results 
            WHERE user_id = quiz_results.user_id 
            ORDER BY created_at DESC 
            LIMIT 1000
        )
        """)
        
        # Keep only tasks from last 6 months
        c.execute("""
        DELETE FROM tasks 
        WHERE date < date('now', '-6 months') 
        AND done = 1
        """)
        
        conn.commit()
        conn.close()
        
        logger.info("Old data cleanup completed")
        
    except Exception as e:
        logger.error(f"Error during data cleanup: {e}")


async def send_reminder_to_inactive_users(context: ContextTypes.DEFAULT_TYPE):
    """Send reminder to users who haven't completed tasks recently"""
    db = Database(DB_PATH)
    
    try:
        conn = db.get_connection()
        c = conn.cursor()
        
        # Find users who haven't completed any task in the last 3 days
        c.execute("""
        SELECT u.user_id, u.chat_id, u.first_name
        FROM users u
        WHERE u.user_id NOT IN (
            SELECT DISTINCT t.user_id 
            FROM tasks t 
            WHERE t.done = 1 
            AND t.completed_at >= date('now', '-3 days')
        )
        AND EXISTS (
            SELECT 1 FROM tasks t2 
            WHERE t2.user_id = u.user_id 
            AND t2.date >= date('now', '-7 days')
        )
        """)
        
        inactive_users = c.fetchall()
        conn.close()
        
        logger.info(f"Sending reminder to {len(inactive_users)} inactive users")
        
        for user_id, chat_id, first_name in inactive_users:
            try:
                text = (
                    f"👋 **Chào {first_name}!**\n\n"
                    "🤔 Mình thấy bạn chưa hoàn thành task nào trong vài ngày qua.\n\n"
                    "📚 Hãy gõ `/today` để xem tasks hôm nay và tiếp tục hành trình học tiếng Nhật nhé!\n\n"
                    "💪 Kiên trì là chìa khóa thành công! 🎌"
                )
                
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    parse_mode=ParseMode.MARKDOWN
                )
                logger.debug(f"Reminder sent to inactive user {user_id}")
                
            except Exception as e:
                logger.error(f"Error sending reminder to user {user_id}: {e}")
                
    except Exception as e:
        logger.error(f"Error finding inactive users: {e}")


async def send_motivation_message(context: ContextTypes.DEFAULT_TYPE):
    """Send motivational messages to users with good streaks"""
    db = Database(DB_PATH)
    users = db.get_all_users()
    
    motivation_messages = {
        7: "🎉 Xuất sắc! Bạn đã học liên tục 1 tuần!",
        14: "🌟 Tuyệt vời! 2 tuần kiên trì! Tiếp tục như vậy!",
        30: "🏆 Đáng kinh ngạc! 1 tháng không nghỉ! Bạn là nhà vô địch!",
        50: "👑 Phi thường! 50 ngày streak! Bạn là huyền thoại!",
        100: "🎊 Không thể tin được! 100 ngày! Bạn đã làm được điều không tưởng!"
    }
    
    for user_id, chat_id, first_name in users:
        try:
            stats = db.get_user_stats(user_id)
            streak = stats.get('current_streak', 0)
            
            if streak in motivation_messages:
                text = (
                    f"🔥 **{first_name}!** 🔥\n\n"
                    f"{motivation_messages[streak]}\n\n"
                    f"🎯 Streak hiện tại: **{streak} ngày**\n\n"
                    "Keep it up! 日本語がんばって！"
                )
                
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    parse_mode=ParseMode.MARKDOWN
                )
                logger.info(f"Motivation message sent to user {user_id} for {streak}-day streak")
                
        except Exception as e:
            logger.error(f"Error sending motivation message to user {user_id}: {e}")