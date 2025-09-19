"""
Bot command handlers for Telegram Study Assistant
"""
import logging
from datetime import date
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from database import Database
from quiz_generator import QuizGenerator
from constants import (
    BOT_MESSAGES, ERROR_MESSAGES, AVAILABLE_TASK_TYPES,
    TASK_TYPE_EMOJIS, TASK_TYPE_NAMES
)
from utils import (
    validate_date_range, validate_plan_numbers, parse_addtask_command,
    validate_task_id, format_date_vietnamese, format_task_list,
    calculate_completion_stats, create_progress_bar, format_stats_by_type,
    format_detailed_stats_by_type, format_plan_summary, is_valid_quiz_answer,
    format_quiz_result
)
from config import MAX_PLAN_DAYS

logger = logging.getLogger(__name__)


class StudyBotHandlers:
    """Contains all bot command handlers"""
    
    def __init__(self, db: Database):
        self.db = db
        self.quiz_generator = QuizGenerator(db)
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        self.db.save_user(user.id, update.effective_chat.id, user.username, user.first_name)
        
        text = BOT_MESSAGES['welcome'].format(name=user.first_name)
        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
        logger.info(f"User {user.id} ({user.first_name}) started the bot")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        await update.message.reply_text(BOT_MESSAGES['help'], parse_mode=ParseMode.MARKDOWN)
    
    async def setplan_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /setplan command"""
        args = context.args
        if len(args) != 4:
            await update.message.reply_text(
                ERROR_MESSAGES['invalid_setplan_syntax'], 
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        start_date, end_date, total_words_str, total_grammar_str = args
        
        # Validate dates
        date_valid, date_error, sd, ed = validate_date_range(start_date, end_date, MAX_PLAN_DAYS)
        if not date_valid:
            await update.message.reply_text(date_error)
            return
        
        # Validate numbers
        num_valid, num_error, total_words, total_grammar = validate_plan_numbers(
            total_words_str, total_grammar_str
        )
        if not num_valid:
            await update.message.reply_text(num_error)
            return
        
        # Create plan
        user_id = update.effective_user.id
        try:
            plan_id = self.db.create_plan(user_id, start_date, end_date, total_words, total_grammar)
            
            if plan_id > 0:
                days = (ed - sd).days + 1
                words_per_day = max(1, total_words // days)
                
                text = format_plan_summary(
                    start_date, end_date, total_words, total_grammar, words_per_day, days
                )
                await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
                logger.info(f"Plan created for user {user_id}: {total_words} words, {total_grammar} grammar")
            else:
                await update.message.reply_text("❌ Có lỗi khi tạo kế hoạch. Vui lòng thử lại!")
                
        except Exception as e:
            logger.error(f"Error creating plan for user {user_id}: {e}")
            await update.message.reply_text("❌ Có lỗi khi tạo kế hoạch. Vui lòng thử lại!")
    
    async def today_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /today command"""
        user_id = update.effective_user.id
        today = date.today()
        tasks = self.db.get_tasks_for_date(user_id, today)
        
        if not tasks:
            date_str = format_date_vietnamese(today)
            text = BOT_MESSAGES['no_tasks_today'].format(date=date_str)
            await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
            return
        
        # Format tasks
        stats = calculate_completion_stats(tasks)
        task_lines = format_task_list(tasks, show_status=True)
        
        # Build message
        date_str = format_date_vietnamese(today)
        text_lines = [f"📅 **Tasks hôm nay ({date_str})**\n"]
        text_lines.extend(task_lines)
        
        # Add progress
        progress = f"\n📊 **Tiến độ:** {stats['completed']}/{stats['total']} ({stats['completion_rate']:.0f}%)"
        text_lines.append(progress)
        text_lines.append(f"\n💡 Gõ `/done <task_id>` để đánh dấu hoàn thành")
        
        await update.message.reply_text('\n'.join(text_lines), parse_mode=ParseMode.MARKDOWN)
    
    async def addtask_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /addtask command"""
        raw_text = update.message.text.partition(" ")[2].strip()
        
        # Parse command
        is_valid, error_msg, date_str, description, task_type = parse_addtask_command(raw_text)
        
        if not is_valid:
            await update.message.reply_text(
                ERROR_MESSAGES['invalid_addtask_syntax'], 
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        # Additional validation
        if error_msg == "Mô tả không được để trống":
            await update.message.reply_text(ERROR_MESSAGES['empty_description'])
            return
        elif error_msg == "Định dạng ngày không hợp lệ":
            await update.message.reply_text(ERROR_MESSAGES['date_format_error'])
            return
        
        # Add task
        user_id = update.effective_user.id
        try:
            from datetime import datetime
            task_date = datetime.fromisoformat(date_str).date()
            self.db.add_custom_task(user_id, task_date, task_type, description)
            
            date_formatted = format_date_vietnamese(task_date)
            text = (
                f"✅ **Đã thêm task thành công!**\n\n"
                f"📅 **Ngày:** {date_formatted}\n"
                f"📝 **Loại:** {task_type}\n"
                f"📋 **Nội dung:** {description}"
            )
            await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
            logger.info(f"Custom task added for user {user_id}: {task_type} on {date_str}")
            
        except Exception as e:
            logger.error(f"Error adding custom task: {e}")
            await update.message.reply_text("❌ Có lỗi khi thêm task. Vui lòng thử lại!")
    
    async def done_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /done command"""
        args = context.args
        if not args:
            await update.message.reply_text(
                ERROR_MESSAGES['invalid_done_syntax'], 
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        # Validate task ID
        is_valid, error_msg, task_id = validate_task_id(args[0])
        if not is_valid:
            await update.message.reply_text(ERROR_MESSAGES['invalid_task_id'])
            return
        
        # Mark task as done
        success = self.db.mark_task_done(task_id)
        
        if success:
            await update.message.reply_text(f"✅ Đã đánh dấu task {task_id} hoàn thành! 🎉")
            logger.info(f"Task {task_id} marked as done")
        else:
            error_text = ERROR_MESSAGES['task_not_found'].format(task_id=task_id)
            await update.message.reply_text(error_text)
    
    async def progress_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /progress command"""
        user_id = update.effective_user.id
        stats = self.db.get_user_stats(user_id)
        
        if not stats or stats['total_tasks'] == 0:
            text = (
                "📊 **Tiến độ học tập**\n\n"
                "🤔 Chưa có dữ liệu!\n\n"
                "Hãy tạo kế hoạch học tập với `/setplan` để bắt đầu theo dõi tiến độ."
            )
            await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
            return
        
        # Create progress display
        completion_rate = stats['completion_rate']
        progress_bar = create_progress_bar(completion_rate)
        
        text_lines = [
            "📊 **TIẾN ĐỘ HỌC TẬP**\n",
            f"🎯 **Tổng quan:** {stats['completed_tasks']}/{stats['total_tasks']} tasks",
            f"📈 **Tỷ lệ hoàn thành:** {completion_rate:.1f}%",
            f"📊 `{progress_bar}` {completion_rate:.1f}%\n",
            f"🔥 **Streak hiện tại:** {stats['current_streak']} ngày\n"
        ]
        
        if stats['task_by_type']:
            text_lines.append("📚 **Theo loại task:**")
            type_lines = format_stats_by_type(stats['task_by_type'])
            text_lines.extend(type_lines)
        
        if stats['total_quizzes'] > 0:
            text_lines.append(f"\n🧠 **Quiz:** {stats['correct_answers']}/{stats['total_quizzes']} ({stats['quiz_accuracy']:.1f}% đúng)")
        
        text_lines.append(f"\n💡 Gõ `/stats` để xem thống kê chi tiết")
        
        await update.message.reply_text('\n'.join(text_lines), parse_mode=ParseMode.MARKDOWN)
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stats command"""
        user_id = update.effective_user.id
        stats = self.db.get_user_stats(user_id)
        
        if not stats or stats['total_tasks'] == 0:
            text = (
                "📈 **Thống kê học tập**\n\n"
                "🤔 Chưa có dữ liệu để thống kê!\n\n"
                "Hãy tạo kế hoạch học tập và hoàn thành một số tasks để xem thống kê."
            )
            await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
            return
        
        # Build detailed statistics
        text_lines = [
            "📈 **THỐNG KÊ CHI TIẾT**\n",
            f"📊 **Tổng số tasks:** {stats['total_tasks']}",
            f"✅ **Đã hoàn thành:** {stats['completed_tasks']}",
            f"⏳ **Chưa hoàn thành:** {stats['total_tasks'] - stats['completed_tasks']}",
            f"📈 **Tỷ lệ hoàn thành:** {stats['completion_rate']:.1f}%",
            f"🔥 **Streak hiện tại:** {stats['current_streak']} ngày\n"
        ]
        
        if stats['task_by_type']:
            text_lines.append("📚 **Chi tiết theo loại:**")
            detailed_lines = format_detailed_stats_by_type(stats['task_by_type'])
            text_lines.extend(detailed_lines)
        
        if stats['total_quizzes'] > 0:
            text_lines.append(f"\n🧠 **Quiz performance:**")
            text_lines.append(f"  • Tổng quiz: {stats['total_quizzes']}")
            text_lines.append(f"  • Trả lời đúng: {stats['correct_answers']}")
            text_lines.append(f"  • Độ chính xác: {stats['quiz_accuracy']:.1f}%")
        
        await update.message.reply_text('\n'.join(text_lines), parse_mode=ParseMode.MARKDOWN)
    
    async def handle_quiz_answer(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle quiz answers and general messages"""
        text = update.message.text.strip()
        chat_id = str(update.effective_chat.id)
        user_id = update.effective_user.id
        
        # Check if there's a pending quiz
        if 'quiz_data' not in context.bot_data:
            context.bot_data['quiz_data'] = {}
        
        quiz = context.bot_data['quiz_data'].get(chat_id)
        
        if not quiz:
            # No pending quiz
            await update.message.reply_text(
                BOT_MESSAGES['no_pending_quiz'],
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        if not is_valid_quiz_answer(text):
            await update.message.reply_text(ERROR_MESSAGES['invalid_quiz_answer'])
            return
        
        # Process quiz answer
        user_answer = int(text) - 1
        correct_answer = quiz['answer_index']
        is_correct = (user_answer == correct_answer)
        
        # Save quiz result
        try:
            self.quiz_generator.save_quiz_result(quiz, user_id, user_answer, is_correct)
        except Exception as e:
            logger.error(f"Error saving quiz result: {e}")
        
        # Format response
        if is_correct:
            response = f"🎉 **Chính xác!** 🎉\n\n{quiz['explain']}"
        else:
            correct_text = quiz['options'][correct_answer]
            response = format_quiz_result(False, correct_text, correct_answer, quiz['explain'])
        
        # Clear quiz
        context.bot_data['quiz_data'].pop(chat_id, None)
        
        await update.message.reply_text(response, parse_mode=ParseMode.MARKDOWN)
        logger.info(f"Quiz answered by user {user_id}: {'correct' if is_correct else 'incorrect'}")
    
    async def quiz_stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /quizstats command - show detailed quiz statistics"""
        user_id = update.effective_user.id
        quiz_stats = self.quiz_generator.get_quiz_statistics(user_id)
        
        if not quiz_stats or quiz_stats['total_quizzes'] == 0:
            text = (
                "🧠 **Thống kê Quiz**\n\n"
                "🤔 Chưa có dữ liệu quiz!\n\n"
                "Hãy tham gia quiz buổi tối để xem thống kê."
            )
            await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
            return
        
        text_lines = [
            "🧠 **THỐNG KÊ QUIZ CHI TIẾT**\n",
            f"📊 **Tổng quiz:** {quiz_stats['total_quizzes']}",
            f"✅ **Trả lời đúng:** {quiz_stats['correct_answers']}",
            f"📈 **Độ chính xác tổng:** {quiz_stats['overall_accuracy']:.1f}%"
        ]
        
        if quiz_stats['recent_count'] > 0:
            text_lines.append(f"📈 **Độ chính xác gần đây:** {quiz_stats['recent_accuracy']:.1f}% ({quiz_stats['recent_count']} quiz gần nhất)")
        
        # Get difficult words
        difficult_words = self.quiz_generator.get_difficult_words(user_id)
        if difficult_words:
            text_lines.append(f"\n❌ **Từ khó ({len(difficult_words)} từ):**")
            for word_data in difficult_words[:5]:  # Show top 5
                text_lines.append(
                    f"  • {word_data['word']}: {word_data['correct_attempts']}/{word_data['total_attempts']} ({word_data['accuracy']:.0f}%)"
                )
        
        await update.message.reply_text('\n'.join(text_lines), parse_mode=ParseMode.MARKDOWN)
    
    async def reset_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /reset command - reset user's plan (admin only or with confirmation)"""
        user_id = update.effective_user.id
        
        # Simple confirmation mechanism
        if len(context.args) == 0:
            text = (
                "⚠️ **Xác nhận reset**\n\n"
                "Lệnh này sẽ xóa toàn bộ:\n"
                "• Kế hoạch học tập hiện tại\n"
                "• Tất cả tasks\n"
                "• Dữ liệu quiz (không xóa)\n\n"
                "Để xác nhận, gõ: `/reset confirm`"
            )
            await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
            return
        
        if context.args[0].lower() != 'confirm':
            await update.message.reply_text("❌ Lệnh reset cần được xác nhận với `/reset confirm`")
            return
        
        try:
            conn = self.db.get_connection()
            c = conn.cursor()
            
            # Deactivate plans
            c.execute("UPDATE plans SET is_active = 0 WHERE user_id = ?", (user_id,))
            
            # Delete tasks
            c.execute("DELETE FROM tasks WHERE user_id = ?", (user_id,))
            
            conn.commit()
            conn.close()
            
            text = (
                "🔄 **Reset hoàn tất!**\n\n"
                "✅ Đã xóa kế hoạch và tasks hiện tại\n"
                "💾 Dữ liệu quiz được giữ lại\n\n"
                "Gõ `/setplan` để tạo kế hoạch mới!"
            )
            await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
            logger.info(f"User {user_id} reset their data")
            
        except Exception as e:
            logger.error(f"Error resetting data for user {user_id}: {e}")
            await update.message.reply_text("❌ Có lỗi khi reset dữ liệu. Vui lòng thử lại!")
    
    async def list_types_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /types command - show available task types"""
        text_lines = ["📝 **CÁC LOẠI TASK AVAILABLE:**\n"]
        
        for task_type in AVAILABLE_TASK_TYPES:
            emoji = TASK_TYPE_EMOJIS.get(task_type, '📌')
            name = TASK_TYPE_NAMES.get(task_type, task_type.title())
            text_lines.append(f"• `{task_type}` - {emoji} {name}")
        
        text_lines.append(f"\n💡 Sử dụng trong lệnh `/addtask YYYY-MM-DD;mô tả;loại`")
        
        await update.message.reply_text('\n'.join(text_lines), parse_mode=ParseMode.MARKDOWN)