#!/usr/bin/env python3
"""
Database migration script for Telegram Study Assistant
Fixes database schema issues by adding missing columns
"""
import sqlite3
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = "data.db"

def get_table_columns(cursor, table_name):
    """Get list of columns for a table"""
    cursor.execute(f"PRAGMA table_info({table_name})")
    return [column[1] for column in cursor.fetchall()]

def migrate_users_table(cursor):
    """Migrate users table to add missing columns"""
    logger.info("Checking users table...")
    
    columns = get_table_columns(cursor, 'users')
    logger.info(f"Current users table columns: {columns}")
    
    migrations_needed = []
    
    # Check for missing columns
    required_columns = {
        'username': 'TEXT',
        'first_name': 'TEXT', 
        'created_at': 'TEXT DEFAULT CURRENT_TIMESTAMP'
    }
    
    for column_name, column_type in required_columns.items():
        if column_name not in columns:
            migrations_needed.append((column_name, column_type))
    
    # Apply migrations
    for column_name, column_type in migrations_needed:
        try:
            cursor.execute(f"ALTER TABLE users ADD COLUMN {column_name} {column_type}")
            logger.info(f"✅ Added column '{column_name}' to users table")
        except Exception as e:
            logger.error(f"❌ Failed to add column '{column_name}': {e}")
    
    if not migrations_needed:
        logger.info("✅ Users table schema is up to date")
    
    return len(migrations_needed)

def migrate_plans_table(cursor):
    """Migrate plans table to add missing columns"""
    logger.info("Checking plans table...")
    
    # Check if table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='plans'")
    if not cursor.fetchone():
        logger.info("Creating plans table...")
        cursor.execute("""
        CREATE TABLE plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            start_date TEXT,
            end_date TEXT,
            total_words INTEGER,
            total_grammar INTEGER,
            words_per_day INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            is_active INTEGER DEFAULT 1,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
        """)
        logger.info("✅ Created plans table")
        return 1
    
    columns = get_table_columns(cursor, 'plans')
    migrations_needed = []
    
    required_columns = {
        'words_per_day': 'INTEGER',
        'is_active': 'INTEGER DEFAULT 1'
    }
    
    for column_name, column_type in required_columns.items():
        if column_name not in columns:
            migrations_needed.append((column_name, column_type))
    
    for column_name, column_type in migrations_needed:
        try:
            cursor.execute(f"ALTER TABLE plans ADD COLUMN {column_name} {column_type}")
            logger.info(f"✅ Added column '{column_name}' to plans table")
        except Exception as e:
            logger.error(f"❌ Failed to add column '{column_name}': {e}")
    
    if not migrations_needed:
        logger.info("✅ Plans table schema is up to date")
    
    return len(migrations_needed)

def migrate_tasks_table(cursor):
    """Migrate tasks table to add missing columns"""
    logger.info("Checking tasks table...")
    
    # Check if table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
    if not cursor.fetchone():
        logger.info("Creating tasks table...")
        cursor.execute("""
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date TEXT,
            type TEXT,
            content TEXT,
            meta TEXT,
            done INTEGER DEFAULT 0,
            completed_at TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
        """)
        logger.info("✅ Created tasks table")
        return 1
    
    columns = get_table_columns(cursor, 'tasks')
    migrations_needed = []
    
    required_columns = {
        'meta': 'TEXT',
        'completed_at': 'TEXT',
        'created_at': 'TEXT DEFAULT CURRENT_TIMESTAMP'
    }
    
    for column_name, column_type in required_columns.items():
        if column_name not in columns:
            migrations_needed.append((column_name, column_type))
    
    for column_name, column_type in migrations_needed:
        try:
            cursor.execute(f"ALTER TABLE tasks ADD COLUMN {column_name} {column_type}")
            logger.info(f"✅ Added column '{column_name}' to tasks table")
        except Exception as e:
            logger.error(f"❌ Failed to add column '{column_name}': {e}")
    
    if not migrations_needed:
        logger.info("✅ Tasks table schema is up to date")
    
    return len(migrations_needed)

def create_quiz_results_table(cursor):
    """Create quiz results table if it doesn't exist"""
    logger.info("Checking quiz_results table...")
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='quiz_results'")
    if not cursor.fetchone():
        logger.info("Creating quiz_results table...")
        cursor.execute("""
        CREATE TABLE quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            question TEXT,
            user_answer INTEGER,
            correct_answer INTEGER,
            is_correct INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
        """)
        logger.info("✅ Created quiz_results table")
        return 1
    else:
        logger.info("✅ Quiz_results table already exists")
        return 0

def backup_database():
    """Create a backup of the current database"""
    if Path(DB_PATH).exists():
        backup_path = f"{DB_PATH}.backup"
        import shutil
        shutil.copy2(DB_PATH, backup_path)
        logger.info(f"✅ Database backed up to {backup_path}")
        return backup_path
    return None

def migrate_database():
    """Run all database migrations"""
    logger.info("🔧 Starting database migration...")
    
    # Create backup
    backup_path = backup_database()
    
    if not Path(DB_PATH).exists():
        logger.info("Database doesn't exist, will be created during migration")
    
    conn = sqlite3.connect(DB_PATH)
    total_changes = 0
    
    try:
        cursor = conn.cursor()
        
        # Enable foreign keys
        cursor.execute("PRAGMA foreign_keys = ON")
        
        # Run migrations
        total_changes += migrate_users_table(cursor)
        total_changes += migrate_plans_table(cursor)  
        total_changes += migrate_tasks_table(cursor)
        total_changes += create_quiz_results_table(cursor)
        
        # Commit all changes
        conn.commit()
        
        logger.info(f"✅ Database migration completed! Applied {total_changes} changes.")
        
        if total_changes == 0:
            logger.info("No migrations were needed - database schema is up to date")
        
        # Verify schema
        verify_schema(cursor)
        
    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        conn.rollback()
        
        if backup_path:
            logger.info(f"Database backup is available at: {backup_path}")
        
        raise
    finally:
        conn.close()

def verify_schema(cursor):
    """Verify that all required tables and columns exist"""
    logger.info("🔍 Verifying database schema...")
    
    tables = ['users', 'plans', 'tasks', 'quiz_results']
    
    for table in tables:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
        if cursor.fetchone():
            columns = get_table_columns(cursor, table)
            logger.info(f"✅ Table '{table}' has columns: {columns}")
        else:
            logger.error(f"❌ Table '{table}' missing!")
    
    logger.info("✅ Schema verification completed")

def main():
    """Main function"""
    print("🎌 Telegram Study Assistant - Database Migration")
    print("=" * 50)
    
    try:
        migrate_database()
        print("\n🎉 Migration successful! You can now start the bot.")
        print("Run: python main.py")
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        print("Please check the logs and try again.")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())