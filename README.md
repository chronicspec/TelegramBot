# Telegram Study Assistant - Installation Guide

## Cài đặt từng bước

### 1. Yêu cầu hệ thống
- Python 3.11 hoặc 3.12 (khuyến nghị, tránh 3.13)
- Git
- Telegram Bot Token

### 2. Tạo Telegram Bot
1. Mở Telegram, tìm @BotFather
2. Gửi `/newbot` và làm theo hướng dẫn
3. Lưu Bot Token (dạng: `1234567890:ABCdef...`)

### 3. Clone và setup project
```bash
# Clone repository
git clone <repository-url>
cd telegram_study_bot

# Tạo virtual environment
python -m venv venv

# Kích hoạt virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 4. Cài đặt dependencies
```bash
# Upgrade pip
python -m pip install --upgrade pip

# Cài đặt packages
pip install "python-telegram-bot[job-queue]"
pip install python-dotenv
```

### 5. Cấu hình Bot Token
Tạo file `.env` trong thư mục gốc:
```bash
# Tạo file .env
cp .env.example .env
```

Chỉnh sửa file `.env`:
```
BOT_TOKEN=your_telegram_bot_token_here
```

Hoặc sửa trực tiếp trong `config.py`:
```python
BOT_TOKEN = "your_telegram_bot_token_here"
```

### 6. Setup database
```bash
# Chạy migration để tạo database
python migrate_database.py
```

### 7. Chạy bot
```bash
python main.py
```

Nếu thành công, bạn sẽ thấy:
```
🎌 Bot is now running and processing updates...
Press Ctrl+C to stop the bot gracefully
```

### 8. Test bot
1. Mở Telegram
2. Tìm bot của bạn (theo tên đã đặt)
3. Gửi `/start`
4. Bot sẽ phản hồi với menu chào mừng

## Cấu trúc files
```
telegram_study_bot/
├── main.py                 # Entry point
├── config.py              # Cấu hình
├── database.py            # Database operations
├── bot_handlers.py        # Bot command handlers
├── scheduler.py           # Scheduled tasks
├── quiz_generator.py      # Quiz generation
├── constants.py           # Constants và data
├── utils.py               # Utility functions
├── app_initializer.py     # App initialization
├── job_scheduler.py       # Job scheduling
├── migrate_database.py    # Database migration
├── requirements.txt       # Dependencies
├── .env.example          # Environment template
└── data.db               # SQLite database (tự động tạo)
```

## Troubleshooting
### Lỗi thường gặp
**1. ModuleNotFoundError: No module named 'telegram'**
```bash
pip install "python-telegram-bot[job-queue]"
```

**2. AttributeError: 'Updater' object has no attribute...**
```bash
# Đảm bảo dùng Python 3.11/3.12, không phải 3.13
python --version
```

**3. Database errors (table has no column)**
```bash
python migrate_database.py
```

**4. Bot Token invalid**
- Kiểm tra lại token từ @BotFather
- Đảm bảo không có space thừa trong .env

**5. Permission denied**
```bash
# Windows: Chạy Command Prompt as Administrator
# Linux/Mac: 
sudo chmod +x main.py
```

### Kiểm tra cài đặt

```bash
# Kiểm tra Python version
python --version

# Kiểm tra packages
pip list | grep telegram

# Test import
python -c "import telegram; print('Success!')"

# Kiểm tra database
python -c "import sqlite3; print('Database OK')"
```

### Logs và debugging
Bot tự động tạo logs trong thư mục `logs/`:
- `bot.log` - Tất cả hoạt động
- `error.log` - Chỉ lỗi

```bash
# Xem logs real-time
tail -f logs/bot.log

# Xem errors
tail -f logs/error.log
```

## Tính năng chính
- **Study Plan Management**: Tạo và quản lý kế hoạch học tập
- **Automated Reminders**: Nhắc nhở hàng ngày lúc 8:00 sáng
- **Nightly Quiz**: Quiz từ vựng lúc 8:00 tối
- **Progress Tracking**: Theo dõi tiến độ và thống kê
- **Vietnamese/Japanese Support**: Hỗ trợ đầy đủ tiếng Việt

## Commands có sẵn
```
/start      - Bắt đầu sử dụng
/help       - Hướng dẫn chi tiết  
/setplan    - Tạo kế hoạch học tập
/today      - Xem tasks hôm nay
/addtask    - Thêm task tùy chỉnh
/done       - Đánh dấu hoàn thành
/progress   - Xem tiến độ
/stats      - Thống kê chi tiết
/reset      - Reset dữ liệu
```

## Dừng bot
```bash
# Graceful shutdown
Ctrl+C
# Force stop (nếu cần)
Ctrl+Z
kill %1
```
Bot sẽ tự động cleanup và đóng kết nối database khi dừng.
---