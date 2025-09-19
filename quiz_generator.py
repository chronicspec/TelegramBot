"""
Quiz generation and management for Telegram Study Assistant
"""
import random
import logging
from datetime import date
from typing import List, Dict, Optional

from constants import SAMPLE_VOCAB
from database import Database

logger = logging.getLogger(__name__)


class QuizGenerator:
    """Handles quiz generation and management"""
    
    def __init__(self, db: Database):
        self.db = db
    
    def generate_quiz_for_user(self, user_id: int, target_date: date = None) -> Optional[Dict]:
        """Generate a vocabulary quiz based on user's vocab tasks"""
        if target_date is None:
            target_date = date.today()
        
        # Get vocabulary from today's tasks
        vocab_items = self.db.get_vocab_for_date(user_id, target_date)
        
        if not vocab_items:
            logger.debug(f"No vocabulary found for user {user_id} on {target_date}")
            return None
        
        # Choose random word
        chosen_word = random.choice(vocab_items)
        
        # Find meaning from sample vocabulary
        meaning = self._find_word_meaning(chosen_word)
        
        if not meaning:
            logger.warning(f"Meaning not found for word: {chosen_word}")
            return None
        
        # Create quiz options
        options = self._create_quiz_options(meaning)
        
        if len(options) < 4:
            logger.warning("Not enough options for quiz")
            return None
        
        # Shuffle options and find correct answer index
        random.shuffle(options)
        correct_index = options.index(meaning)
        
        quiz_data = {
            'question': f"**{chosen_word}** có nghĩa là gì?",
            'options': options,
            'answer_index': correct_index,
            'explain': f"✅ **Đáp án:** {meaning}\n💡 Hãy ghi nhớ từ này nhé!",
            'word': chosen_word,
            'correct_meaning': meaning
        }
        
        logger.debug(f"Quiz generated for user {user_id}: {chosen_word}")
        return quiz_data
    
    def _find_word_meaning(self, word: str) -> Optional[str]:
        """Find meaning of a word from the sample vocabulary"""
        # Clean the word (remove reading parts in parentheses for matching)
        clean_word = word.split(' ')[0] if ' ' in word else word
        
        for vocab in SAMPLE_VOCAB:
            vocab_word = vocab["jp"].split(' ')[0]  # Get the kanji/hiragana part
            
            # Try exact match first
            if clean_word == vocab_word or word == vocab["jp"]:
                return vocab["meaning"]
            
            # Try partial match
            if clean_word in vocab["jp"] or vocab_word in word:
                return vocab["meaning"]
        
        return None
    
    def _create_quiz_options(self, correct_meaning: str) -> List[str]:
        """Create quiz options with one correct and three wrong answers"""
        # Get wrong meanings
        wrong_meanings = []
        for vocab in SAMPLE_VOCAB:
            meaning = vocab["meaning"]
            if meaning != correct_meaning and meaning not in wrong_meanings:
                wrong_meanings.append(meaning)
        
        # Ensure we have enough wrong options
        if len(wrong_meanings) < 3:
            # Add some generic wrong options if needed
            generic_options = [
                "không có nghĩa",
                "nghĩa khác",
                "từ không xác định"
            ]
            for option in generic_options:
                if option not in wrong_meanings and len(wrong_meanings) < 3:
                    wrong_meanings.append(option)
        
        # Select 3 random wrong answers
        random.shuffle(wrong_meanings)
        selected_wrong = wrong_meanings[:3]
        
        # Combine with correct answer
        return [correct_meaning] + selected_wrong
    
    def create_custom_quiz(self, word: str, correct_meaning: str, wrong_options: List[str]) -> Dict:
        """Create a custom quiz with provided options"""
        all_options = [correct_meaning] + wrong_options[:3]
        random.shuffle(all_options)
        correct_index = all_options.index(correct_meaning)
        
        return {
            'question': f"**{word}** có nghĩa là gì?",
            'options': all_options,
            'answer_index': correct_index,
            'explain': f"✅ **Đáp án:** {correct_meaning}\n💡 Hãy ghi nhớ từ này nhé!",
            'word': word,
            'correct_meaning': correct_meaning
        }
    
    def validate_quiz_answer(self, quiz_data: Dict, user_answer: str) -> tuple[bool, int, str]:
        """
        Validate user's quiz answer
        Returns: (is_correct, user_answer_index, explanation)
        """
        try:
            user_answer_index = int(user_answer) - 1  # Convert to 0-based index
            correct_index = quiz_data['answer_index']
            is_correct = user_answer_index == correct_index
            
            return is_correct, user_answer_index, quiz_data['explain']
            
        except (ValueError, KeyError) as e:
            logger.error(f"Error validating quiz answer: {e}")
            return False, -1, "Lỗi xử lý câu trả lời"
    
    def get_quiz_statistics(self, user_id: int) -> Dict:
        """Get quiz statistics for a user"""
        try:
            conn = self.db.get_connection()
            c = conn.cursor()
            
            # Overall stats
            c.execute("""
            SELECT 
                COUNT(*) as total_quizzes,
                SUM(is_correct) as correct_answers,
                AVG(CAST(is_correct as FLOAT)) * 100 as accuracy
            FROM quiz_results WHERE user_id = ?
            """, (user_id,))
            
            total, correct, accuracy = c.fetchone()
            
            # Recent performance (last 10 quizzes)
            c.execute("""
            SELECT is_correct FROM quiz_results 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT 10
            """, (user_id,))
            
            recent_results = [row[0] for row in c.fetchall()]
            recent_accuracy = (sum(recent_results) / len(recent_results) * 100) if recent_results else 0
            
            return {
                'total_quizzes': total or 0,
                'correct_answers': correct or 0,
                'overall_accuracy': accuracy or 0,
                'recent_accuracy': recent_accuracy,
                'recent_count': len(recent_results)
            }
            
        except Exception as e:
            logger.error(f"Error getting quiz statistics: {e}")
            return {}
        finally:
            conn.close()
    
    def get_word_frequency(self, user_id: int) -> Dict[str, int]:
        """Get frequency of words that appeared in quizzes"""
        try:
            conn = self.db.get_connection()
            c = conn.cursor()
            
            c.execute("""
            SELECT question, COUNT(*) as frequency
            FROM quiz_results 
            WHERE user_id = ?
            GROUP BY question
            ORDER BY frequency DESC
            """, (user_id,))
            
            frequency_data = {}
            for question, freq in c.fetchall():
                # Extract word from question
                if '**' in question:
                    word = question.split('**')[1]
                    frequency_data[word] = freq
            
            return frequency_data
            
        except Exception as e:
            logger.error(f"Error getting word frequency: {e}")
            return {}
        finally:
            conn.close()
    
    def save_quiz_result(self, user_id: int, quiz_data: Dict, user_answer: int, is_correct: bool):
        """Save quiz result to database"""
        try:
            self.db.save_quiz_result(
                user_id=user_id,
                question=quiz_data['question'],
                user_answer=user_answer,
                correct_answer=quiz_data['answer_index'],
                is_correct=is_correct
            )
            logger.debug(f"Quiz result saved for user {user_id}")
        except Exception as e:
            logger.error(f"Error saving quiz result: {e}")
    
    def get_difficult_words(self, user_id: int) -> List[Dict]:
        """Get words that user frequently gets wrong"""
        try:
            conn = self.db.get_connection()
            c = conn.cursor()
            
            c.execute("""
            SELECT 
                question,
                COUNT(*) as total_attempts,
                SUM(is_correct) as correct_attempts,
                (CAST(SUM(is_correct) as FLOAT) / COUNT(*)) as accuracy
            FROM quiz_results 
            WHERE user_id = ?
            GROUP BY question
            HAVING total_attempts >= 2 AND accuracy < 0.5
            ORDER BY accuracy ASC, total_attempts DESC
            """, (user_id,))
            
            difficult_words = []
            for question, total, correct, accuracy in c.fetchall():
                if '**' in question:
                    word = question.split('**')[1]
                    difficult_words.append({
                        'word': word,
                        'total_attempts': total,
                        'correct_attempts': correct or 0,
                        'accuracy': accuracy * 100 if accuracy else 0
                    })
            
            return difficult_words
            
        except Exception as e:
            logger.error(f"Error getting difficult words: {e}")
            return []
        finally:
            conn.close()