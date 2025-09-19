"""
Constants and sample data for Telegram Study Assistant
"""

# Bot settings and limits
MAX_CONTENT_DISPLAY_LENGTH = 60
MAX_PLAN_DAYS = 365
MIN_WORDS_PER_DAY = 1
QUIZ_OPTIONS_COUNT = 4

# Sample vocabulary pool
SAMPLE_VOCAB = [
    {"jp": "ねこ (neko)", "meaning": "mèo", "level": "basic"},
    {"jp": "いぬ (inu)", "meaning": "chó", "level": "basic"},
    {"jp": "ありがとう (arigatou)", "meaning": "cảm ơn", "level": "basic"},
    {"jp": "こんにちは (konnichiwa)", "meaning": "xin chào (buổi trưa)", "level": "basic"},
    {"jp": "さようなら (sayounara)", "meaning": "tạm biệt", "level": "basic"},
    {"jp": "水 (みず, mizu)", "meaning": "nước", "level": "basic"},
    {"jp": "山 (やま, yama)", "meaning": "núi", "level": "basic"},
    {"jp": "日 (ひ, hi/nichi)", "meaning": "ngày/mặt trời", "level": "basic"},
    {"jp": "月 (つき, tsuki)", "meaning": "mặt trăng/tháng", "level": "basic"},
    {"jp": "本 (ほん, hon)", "meaning": "sách", "level": "basic"},
    {"jp": "食べる (たべる, taberu)", "meaning": "ăn", "level": "intermediate"},
    {"jp": "飲む (のむ, nomu)", "meaning": "uống", "level": "intermediate"},
    {"jp": "学校 (がっこう, gakkou)", "meaning": "trường học", "level": "intermediate"},
    {"jp": "先生 (せんせい, sensei)", "meaning": "giáo viên", "level": "intermediate"},
    {"jp": "学生 (がくせい, gakusei)", "meaning": "học sinh", "level": "intermediate"},
    {"jp": "家 (いえ, ie)", "meaning": "nhà", "level": "basic"},
    {"jp": "車 (くるま, kuruma)", "meaning": "xe hơi", "level": "basic"},
    {"jp": "電車 (でんしゃ, densha)", "meaning": "tàu điện", "level": "intermediate"},
    {"jp": "駅 (えき, eki)", "meaning": "ga tàu", "level": "intermediate"},
    {"jp": "病院 (びょういん, byouin)", "meaning": "bệnh viện", "level": "intermediate"},
]

# Grammar topics pool
GRAMMAR_TOPICS = [
    "Hiragana cơ bản - あ行",
    "Hiragana cơ bản - か行", 
    "Katakana cơ bản - ア行",
    "Katakana cơ bản - カ行",
    "Kanji N5 - Số đếm",
    "Kanji N5 - Thời gian",
    "Trợ từ は (wa) - Chủ đề",
    "Trợ từ が (ga) - Chủ ngữ",
    "Trợ từ を (wo) - Tân ngữ",
    "Trợ từ に (ni) - Thời gian, địa điểm",
    "Trợ từ で (de) - Phương tiện, địa điểm",
    "Trợ từ へ (e) - Hướng di chuyển",
    "Thì quá khứ động từ - た形",
    "Thì hiện tại tiếp diễn - ている",
    "Tính từ い-adjective - Chia thì",
    "Tính từ な-adjective - Chia thì",
    "Câu hỏi với か - Cơ bản",
    "Câu hỏi với 何 (nani) - Gì",
    "Câu hỏi với どこ (doko) - Đâu",
    "Câu hỏi với いつ (itsu) - Khi nào",
]

# Task type emojis
TASK_TYPE_EMOJIS = {
    'vocab': '📝',
    'grammar': '📖',
    'listening': '🎧',
    'reading': '📚',
    'writing': '✍️',
    'speaking': '🗣️',
    'review': '🔄',
    'test': '📋',
    'custom': '📌'
}

# Task type names in Vietnamese
TASK_TYPE_NAMES = {
    'vocab': 'Từ vựng',
    'grammar': 'Ngữ pháp',
    'listening': 'Luyện nghe',
    'reading': 'Đọc hiểu',
    'writing': 'Viết',
    'speaking': 'Nói',
    'review': 'Ôn tập',
    'test': 'Kiểm tra',
    'custom': 'Tùy chỉnh'
}

# Available task types for user selection
AVAILABLE_TASK_TYPES = [
    'vocab', 'grammar', 'listening', 
    'reading', 'writing', 'speaking'
]

# Bot messages
BOT_MESSAGES = {
    'welcome': (
        "Xin chào {name}! 👋\n\n"
        "🎌 Mình là Study Assistant - trợ lý học tiếng Nhật của bạn!\n\n"
        "📚 Các lệnh có sẵn:\n"
        "• /help - Xem hướng dẫn chi tiết\n"
        "• /setplan - Tạo kế hoạch học tập\n"
        "• /today - Xem tasks hôm nay\n"
        "• /progress - Xem tiến độ học tập\n"
        "• /stats - Thống kê chi tiết\n\n"
        "Hãy bắt đầu với /setplan để tạo kế hoạch học tập của bạn! 🚀"
    ),

    'help': (
        "📖 **HƯỚNG DẪN SỬ DỤNG**\n\n"
        "**🎯 Tạo kế hoạch học tập:**\n"
        "`/setplan <ngày_bắt_đầu> <ngày_kết_thúc> <tổng_từ_vựng> <tổng_ngữ_pháp>`\n"
        "Ví dụ: `/setplan 2025-09-20 2025-12-20 300 50`\n\n"
        "**📝 Quản lý tasks:**\n"
        "• `/today` - Xem tasks hôm nay\n"
        "• `/addtask YYYY-MM-DD;mô tả;loại` - Thêm task tùy chỉnh\n"
        "• `/done <task_id>` - Đánh dấu hoàn thành\n\n"
        "**📊 Theo dõi tiến độ:**\n"
        "• `/progress` - Tiến độ tổng quan\n"
        "• `/stats` - Thống kê chi tiết\n\n"
        "**🤖 Tính năng tự động:**\n"
        "• Nhắc nhở hàng ngày lúc 8:00 sáng\n"
        "• Quiz từ vựng lúc 8:00 tối\n\n"
        "**💡 Lưu ý:** Bot hỗ trợ timezone Việt Nam (UTC+7)"
    ),

    'no_quiz': (
        "🌙 **Chào buổi tối {name}!**\n\n"
        "📝 Hôm nay không có từ vựng để quiz.\n\n"
        "💡 Hãy hoàn thành tasks từ vựng để có quiz vào ngày mai!"
    ),

    'no_tasks_today': (
        "📅 **Hôm nay ({date})**\n\n"
        "🎉 Không có task nào được lên lịch!\n\n"
        "Bạn có thể:\n"
        "• Tạo kế hoạch mới với `/setplan`\n"
        "• Thêm task tùy chỉnh với `/addtask`"
    ),

    'no_pending_quiz': (
        "🤖 Bot hiện không có quiz đang chờ trả lời.\n\n"
        "💡 Bạn có thể:\n"
        "• Gõ `/today` để xem tasks hôm nay\n"
        "• Gõ `/help` để xem hướng dẫn\n"
        "• Chờ quiz buổi tối lúc 20:00"
    )
}

# Error messages
ERROR_MESSAGES = {
    'invalid_setplan_syntax': (
        "❌ Sai cú pháp!\n\n"
        "**Cách sử dụng:**\n"
        "`/setplan <ngày_bắt_đầu> <ngày_kết_thúc> <tổng_từ_vựng> <tổng_ngữ_pháp>`\n\n"
        "**Ví dụ:**\n"
        "`/setplan 2025-09-20 2025-12-20 300 50`\n"
        "(Học 300 từ vựng và 50 điểm ngữ pháp từ 20/9 đến 20/12/2025)"
    ),

    'invalid_addtask_syntax': (
        "❌ Sai cú pháp!\n\n"
        "**Cách sử dụng:**\n"
        "`/addtask YYYY-MM-DD;mô tả;loại`\n\n"
        "**Các loại task:**\n"
        "• `vocab` - Từ vựng\n"
        "• `grammar` - Ngữ pháp\n"
        "• `listening` - Luyện nghe\n"
        "• `reading` - Đọc hiểu\n"
        "• `writing` - Viết\n"
        "• `speaking` - Nói\n\n"
        "**Ví dụ:**\n"
        "`/addtask 2025-09-20;Ôn tập từ vựng N5;vocab`"
    ),

    'invalid_done_syntax': (
        "❌ Vui lòng nhập task ID!\n\n"
        "Ví dụ: `/done 123`"
    ),

    'task_not_found': "❌ Không tìm thấy task {task_id} hoặc đã có lỗi xảy ra!",

    'date_validation_error': "❌ Ngày kết thúc phải sau ngày bắt đầu!",

    'number_validation_error': "❌ Số lượng từ vựng phải > 0, ngữ pháp ≥ 0!",

    'plan_too_long': "❌ Kế hoạch không nên dài quá 1 năm!",

    'date_format_error': "❌ Định dạng ngày không hợp lệ! Sử dụng YYYY-MM-DD",

    'empty_description': "❌ Mô tả task không được để trống!",

    'invalid_task_id': "❌ Task ID phải là một số!",

    'invalid_quiz_answer': "❌ Vui lòng trả lời bằng số 1, 2, 3 hoặc 4!"
}