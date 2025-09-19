"""
Utility functions for Telegram Study Assistant
"""
from datetime import datetime, date
from typing import List, Tuple, Dict, Any

from constants import TASK_TYPE_EMOJIS, TASK_TYPE_NAMES

# Constants that might not be in constants.py yet
MAX_CONTENT_DISPLAY_LENGTH = 60


def format_date_vietnamese(target_date: date) -> str:
    """Format date in Vietnamese format"""
    return target_date.strftime('%d/%m/%Y')


def validate_date_range(start_date: str, end_date: str, max_days: int = 365) -> Tuple[bool, str, date, date]:
    """
    Validate date range for study plan
    Returns: (is_valid, error_message, start_date_obj, end_date_obj)
    """
    try:
        sd = datetime.fromisoformat(start_date).date()
        ed = datetime.fromisoformat(end_date).date()

        if ed <= sd:
            return False, "❌ Ngày kết thúc phải sau ngày bắt đầu!", None, None

        days = (ed - sd).days + 1
        if days > max_days:
            return False, f"❌ Kế hoạch không nên dài quá {max_days} ngày!", None, None

        return True, "", sd, ed

    except ValueError:
        return False, "❌ Định dạng ngày không hợp lệ! Sử dụng YYYY-MM-DD", None, None


def validate_plan_numbers(total_words: str, total_grammar: str) -> Tuple[bool, str, int, int]:
    """
    Validate numbers for study plan
    Returns: (is_valid, error_message, words_int, grammar_int)
    """
    try:
        words = int(total_words)
        grammar = int(total_grammar)

        if words <= 0 or grammar < 0:
            return False, "❌ Số lượng từ vựng phải > 0, ngữ pháp ≥ 0!", None, None

        return True, "", words, grammar

    except ValueError:
        return False, "❌ Từ vựng và ngữ pháp phải là số nguyên!", None, None


def truncate_content(content: str, max_length: int = MAX_CONTENT_DISPLAY_LENGTH) -> str:
    """Truncate content for display"""
    if len(content) <= max_length:
        return content
    return content[:max_length-3] + "..."


def get_task_emoji(task_type: str) -> str:
    """Get emoji for task type"""
    return TASK_TYPE_EMOJIS.get(task_type, '📌')


def get_task_name(task_type: str) -> str:
    """Get Vietnamese name for task type"""
    return TASK_TYPE_NAMES.get(task_type, task_type.title())


def format_task_content(task_type: str, content: str) -> str:
    """Format task content based on type"""
    if task_type == 'vocab' and ',' in content:
        # Show word count for vocab tasks
        word_count = len([w for w in content.split(',') if w.strip()])
        return f"{word_count} từ vựng mới"
    else:
        return truncate_content(content)


def create_progress_bar(percentage: float, length: int = 10) -> str:
    """Create a visual progress bar"""
    filled = int(percentage / 100 * length)
    return "█" * filled + "░" * (length - filled)


def group_tasks_by_type(tasks: List[Tuple]) -> Dict[str, List[Tuple]]:
    """Group tasks by their type"""
    task_groups = {}
    for task_id, task_type, content, done in tasks:
        if task_type not in task_groups:
            task_groups[task_type] = []
        task_groups[task_type].append((task_id, content, done))
    return task_groups


def calculate_completion_stats(tasks: List[Tuple]) -> Dict[str, Any]:
    """Calculate completion statistics for tasks"""
    if not tasks:
        return {
            'total': 0,
            'completed': 0,
            'completion_rate': 0
        }

    total = len(tasks)
    completed = sum(1 for _, _, _, done in tasks if done)
    completion_rate = (completed / total * 100) if total > 0 else 0

    return {
        'total': total,
        'completed': completed,
        'completion_rate': completion_rate
    }


def format_task_list(tasks: List[Tuple], show_status: bool = True) -> List[str]:
    """Format task list for display"""
    if not tasks:
        return []

    task_groups = group_tasks_by_type(tasks)
    formatted_lines = []

    for task_type, type_tasks in task_groups.items():
        emoji = get_task_emoji(task_type)
        type_name = get_task_name(task_type)

        formatted_lines.append(f"\n{emoji} **{type_name}:**")

        for task_id, content, done in type_tasks:
            if show_status:
                status = "✅" if done else "❌"
                status_text = f" {status}"
            else:
                status_text = ""

            display_content = format_task_content(task_type, content)
            formatted_lines.append(f"  `{task_id}.` {display_content}{status_text}")

    return formatted_lines


def format_stats_by_type(task_by_type: List[Tuple]) -> List[str]:
    """Format task statistics by type"""
    if not task_by_type:
        return []

    formatted_lines = []
    for task_type, total, completed in task_by_type:
        completed = completed or 0
        rate = (completed / total * 100) if total > 0 else 0
        emoji = get_task_emoji(task_type)
        name = get_task_name(task_type)
        formatted_lines.append(f"  {emoji} {name}: {completed}/{total} ({rate:.0f}%)")

    return formatted_lines


def format_detailed_stats_by_type(task_by_type: List[Tuple]) -> List[str]:
    """Format detailed task statistics by type"""
    if not task_by_type:
        return []

    formatted_lines = []
    for task_type, total, completed in task_by_type:
        completed = completed or 0
        pending = total - completed
        rate = (completed / total * 100) if total > 0 else 0
        name = get_task_name(task_type)

        formatted_lines.extend([
            f"  **{name}:**",
            f"    • Tổng: {total}",
            f"    • Hoàn thành: {completed} ({rate:.0f}%)",
            f"    • Còn lại: {pending}"
        ])

    return formatted_lines


def parse_addtask_command(raw_text: str) -> Tuple[bool, str, str, str, str]:
    """
    Parse /addtask command
    Returns: (is_valid, error_message, date_str, description, task_type)
    """
    if not raw_text or raw_text.count(';') != 2:
        return False, "Sai format", "", "", ""

    try:
        parts = [p.strip() for p in raw_text.split(';', 2)]
        date_str, description, task_type = parts

        if not description:
            return False, "Mô tả không được để trống", "", "", ""

        # Validate date format
        datetime.fromisoformat(date_str)

        return True, "", date_str, description, task_type

    except ValueError:
        return False, "Định dạng ngày không hợp lệ", "", "", ""


def validate_task_id(task_id_str: str) -> Tuple[bool, str, int]:
    """
    Validate task ID
    Returns: (is_valid, error_message, task_id_int)
    """
    try:
        task_id = int(task_id_str)
        return True, "", task_id
    except ValueError:
        return False, "Task ID phải là một số!", None


def format_plan_summary(start_date: str, end_date: str, total_words: int, 
                       total_grammar: int, words_per_day: int, days: int) -> str:
    """Format study plan summary"""
    return (
        f"✅ **Kế hoạch đã được tạo thành công!**\n\n"
        f"📅 **Thời gian:** {start_date} → {end_date} ({days} ngày)\n"
        f"📚 **Từ vựng:** {total_words} từ (~{words_per_day} từ/ngày)\n"
        f"📖 **Ngữ pháp:** {total_grammar} chủ đề\n\n"
        f"🎯 Bot sẽ tự động gửi:\n"
        f"• Checklist hàng ngày lúc 8:00 sáng\n"
        f"• Quiz từ vựng lúc 8:00 tối\n\n"
        f"Gõ `/today` để xem tasks hôm nay! 🚀"
    )


def format_quiz_message(first_name: str, question: str, options: List[str]) -> str:
    """Format quiz message"""
    lines = [
        f"🌙 **Quiz buổi tối cho {first_name}!** 🧠\n",
        f"❓ {question}\n"
    ]

    for idx, option in enumerate(options, start=1):
        lines.append(f"{idx}. {option}")

    lines.append("\n💡 **Trả lời bằng số 1-4**")

    return '\n'.join(lines)


def format_quiz_result(is_correct: bool, correct_option: str, correct_index: int, explanation: str) -> str:
    """Format quiz result message"""
    if is_correct:
        return f"🎉 **Chính xác!** 🎉\n\n{explanation}"
    else:
        return (
            f"❌ **Sai rồi!**\n\n"
            f"Đáp án đúng là: **{correct_index + 1}. {correct_option}**\n\n"
            f"{explanation}"
        )


def format_daily_checklist_header(first_name: str, target_date: date) -> str:
    """Format daily checklist header"""
    date_str = format_date_vietnamese(target_date)
    return (
        f"🌅 **Chào buổi sáng {first_name}!**\n\n"
        f"📅 **Checklist hôm nay ({date_str}):**\n"
    )


def format_daily_checklist_footer(completed: int, total: int) -> str:
    """Format daily checklist footer"""
    return (
        f"\n📊 Tiến độ: {completed}/{total}\n"
        "💡 Gõ `/done <id>` để đánh dấu hoàn thành!"
    )


def is_valid_quiz_answer(answer: str) -> bool:
    """Check if quiz answer is valid"""
    return answer.strip() in ("1", "2", "3", "4")