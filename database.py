"""
Database operations for Telegram Study Assistant
"""
import sqlite3
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Tuple

from constants import SAMPLE_VOCAB, GRAMMAR_TOPICS

logger = logging.getLogger(__name__)


class Database:
    """Database manager for the study assistant bot"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def init_db(self):
        """Initialize database with all required tables"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            
            # Users table
            c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                chat_id INTEGER,
                username TEXT,
                first_name TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """)
            
            # Check if username column exists and add if missing
            c.execute("PRAGMA table_info(users)")
            columns = [column[1] for column in c.fetchall()]
            if 'username' not in columns:
                c.execute("ALTER TABLE users ADD COLUMN username TEXT")
                logger.info("Added username column to users table")
            
            # Plans table
            c.execute("""
            CREATE TABLE IF NOT EXISTS plans (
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
            
            # Tasks table
            c.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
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
            
            # Quiz results table
            c.execute("""
            CREATE TABLE IF NOT EXISTS quiz_results (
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
            
            conn.commit()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Database initialization error: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def save_user(self, user_id: int, chat_id: int, username: str = None, first_name: str = None):
        """Save or update user information"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            
            # Handle None username (some users don't have usernames)
            username = username or ""
            first_name = first_name or ""
            
            c.execute("""
            INSERT OR REPLACE INTO users(user_id, chat_id, username, first_name) 
            VALUES (?, ?, ?, ?)
            """, (user_id, chat_id, username, first_name))
            conn.commit()
            logger.debug(f"User {user_id} saved successfully")
        except Exception as e:
            logger.error(f"Error saving user {user_id}: {e}")
            raise
        finally:
            conn.close()
    
    def get_all_users(self) -> List[Tuple]:
        """Get all users for broadcasting"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            c.execute("SELECT user_id, chat_id, first_name FROM users")
            return c.fetchall()
        except Exception as e:
            logger.error(f"Error getting users: {e}")
            return []
        finally:
            conn.close()
    
    def create_plan(self, user_id: int, start_date: str, end_date: str, 
                   total_words: int, total_grammar: int) -> int:
        """Create a study plan and generate tasks"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            
            # Deactivate old plans
            c.execute("UPDATE plans SET is_active = 0 WHERE user_id = ?", (user_id,))
            
            # Calculate words per day
            sd = datetime.fromisoformat(start_date).date()
            ed = datetime.fromisoformat(end_date).date()
            days = (ed - sd).days + 1
            words_per_day = max(1, total_words // days)
            
            # Insert new plan
            c.execute("""
            INSERT INTO plans(user_id, start_date, end_date, total_words, 
                            total_grammar, words_per_day) 
            VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, start_date, end_date, total_words, total_grammar, words_per_day))
            
            plan_id = c.lastrowid
            
            # Generate tasks
            self._generate_tasks(c, user_id, sd, ed, words_per_day, total_grammar)
            
            conn.commit()
            logger.info(f"Plan created successfully for user {user_id}")
            return plan_id
            
        except Exception as e:
            logger.error(f"Error creating plan: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _generate_tasks(self, cursor, user_id: int, start_date: date, 
                       end_date: date, words_per_day: int, total_grammar: int):
        """Generate vocabulary and grammar tasks"""
        # Delete existing tasks for this period
        cursor.execute("""
        DELETE FROM tasks WHERE user_id = ? AND date BETWEEN ? AND ?
        """, (user_id, start_date.isoformat(), end_date.isoformat()))
        
        days = (end_date - start_date).days + 1
        total_weeks = max(1, (days + 6) // 7)  # Round up
        grammar_per_week = max(0, total_grammar // total_weeks)
        
        vocab_index = 0
        grammar_index = 0
        
        current_date = start_date
        week_number = 0
        
        while current_date <= end_date:
            # Add vocabulary tasks
            vocab_words = []
            for i in range(words_per_day):
                vocab = SAMPLE_VOCAB[vocab_index % len(SAMPLE_VOCAB)]
                vocab_words.append(vocab["jp"])
                vocab_index += 1
            
            if vocab_words:
                content_vocab = ",".join(vocab_words)
                cursor.execute("""
                INSERT INTO tasks(user_id, date, type, content) 
                VALUES (?, ?, ?, ?)
                """, (user_id, current_date.isoformat(), "vocab", content_vocab))
            
            # Add grammar tasks (on Mondays or first day of week)
            if current_date.weekday() == 0 or current_date == start_date:
                for gi in range(grammar_per_week):
                    if grammar_index < len(GRAMMAR_TOPICS):
                        grammar_topic = GRAMMAR_TOPICS[grammar_index]
                        grammar_index += 1
                    else:
                        grammar_topic = f"Ôn tập ngữ pháp #{gi + 1}"
                    
                    cursor.execute("""
                    INSERT INTO tasks(user_id, date, type, content) 
                    VALUES (?, ?, ?, ?)
                    """, (user_id, current_date.isoformat(), "grammar", grammar_topic))
                
                week_number += 1
            
            # Add listening task twice a week
            if current_date.weekday() in [1, 4]:  # Tuesday and Friday
                cursor.execute("""
                INSERT INTO tasks(user_id, date, type, content) 
                VALUES (?, ?, ?, ?)
                """, (user_id, current_date.isoformat(), "listening", "Luyện nghe 15-20 phút"))
            
            current_date += timedelta(days=1)
    
    def get_tasks_for_date(self, user_id: int, target_date: date) -> List[Tuple]:
        """Get all tasks for a specific date"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT id, type, content, done FROM tasks 
            WHERE user_id = ? AND date = ? 
            ORDER BY type, id
            """, (user_id, target_date.isoformat()))
            return c.fetchall()
        except Exception as e:
            logger.error(f"Error getting tasks for user {user_id}, date {target_date}: {e}")
            return []
        finally:
            conn.close()
    
    def add_custom_task(self, user_id: int, task_date: date, task_type: str, description: str):
        """Add a custom task"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            c.execute("""
            INSERT INTO tasks(user_id, date, type, content) 
            VALUES (?, ?, ?, ?)
            """, (user_id, task_date.isoformat(), task_type, description))
            conn.commit()
            logger.debug(f"Custom task added for user {user_id}")
        except Exception as e:
            logger.error(f"Error adding custom task: {e}")
            raise
        finally:
            conn.close()
    
    def mark_task_done(self, task_id: int) -> bool:
        """Mark a task as completed"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            now = datetime.now().isoformat()
            c.execute("""
            UPDATE tasks SET done = 1, completed_at = ? 
            WHERE id = ?
            """, (now, task_id))
            conn.commit()
            success = c.rowcount > 0
            if success:
                logger.debug(f"Task {task_id} marked as done")
            return success
        except Exception as e:
            logger.error(f"Error marking task done: {e}")
            return False
        finally:
            conn.close()
    
    def get_user_stats(self, user_id: int) -> Dict:
        """Get user learning statistics"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            
            # Total tasks and completed tasks
            c.execute("""
            SELECT COUNT(*), SUM(done) FROM tasks WHERE user_id = ?
            """, (user_id,))
            total_tasks, completed_tasks = c.fetchone()
            completed_tasks = completed_tasks or 0
            
            # Tasks by type
            c.execute("""
            SELECT type, COUNT(*), SUM(done) FROM tasks 
            WHERE user_id = ? GROUP BY type
            """, (user_id,))
            task_by_type = c.fetchall()
            
            # Quiz statistics
            c.execute("""
            SELECT COUNT(*), SUM(is_correct) FROM quiz_results WHERE user_id = ?
            """, (user_id,))
            total_quizzes, correct_answers = c.fetchone()
            correct_answers = correct_answers or 0
            
            # Current streak
            streak = self._calculate_streak(c, user_id)
            
            return {
                'total_tasks': total_tasks or 0,
                'completed_tasks': completed_tasks,
                'completion_rate': (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
                'task_by_type': task_by_type,
                'total_quizzes': total_quizzes or 0,
                'correct_answers': correct_answers,
                'quiz_accuracy': (correct_answers / total_quizzes * 100) if total_quizzes > 0 else 0,
                'current_streak': streak
            }
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return {}
        finally:
            conn.close()
    
    def _calculate_streak(self, cursor, user_id: int) -> int:
        """Calculate current daily streak"""
        try:
            cursor.execute("""
            SELECT date, COUNT(*) as total, SUM(done) as completed
            FROM tasks WHERE user_id = ? AND date <= ?
            GROUP BY date ORDER BY date DESC LIMIT 30
            """, (user_id, date.today().isoformat()))
            
            results = cursor.fetchall()
            streak = 0
            
            for date_str, total, completed in results:
                if completed and completed > 0:  # At least one task completed
                    streak += 1
                else:
                    break
            
            return streak
        except Exception as e:
            logger.error(f"Error calculating streak: {e}")
            return 0
    
    def save_quiz_result(self, user_id: int, question: str, user_answer: int, 
                        correct_answer: int, is_correct: bool):
        """Save quiz result"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            c.execute("""
            INSERT INTO quiz_results(user_id, question, user_answer, 
                                   correct_answer, is_correct)
            VALUES (?, ?, ?, ?, ?)
            """, (user_id, question, user_answer, correct_answer, is_correct))
            conn.commit()
            logger.debug(f"Quiz result saved for user {user_id}")
        except Exception as e:
            logger.error(f"Error saving quiz result: {e}")
            raise
        finally:
            conn.close()
    
    def get_vocab_for_date(self, user_id: int, target_date: date) -> List[str]:
        """Get vocabulary words for a specific date"""
        conn = self.get_connection()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT content FROM tasks 
            WHERE user_id = ? AND date = ? AND type = 'vocab'
            """, (user_id, target_date.isoformat()))
            
            vocab_items = []
            for (content,) in c.fetchall():
                if content:
                    words = [w.strip() for w in content.split(',') if w.strip()]
                    vocab_items.extend(words)
            
            return vocab_items
        except Exception as e:
            logger.error(f"Error getting vocab for date: {e}")
            return []
        finally:
            conn.close()