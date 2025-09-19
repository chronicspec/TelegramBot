"""
Job scheduler setup for Telegram Study Assistant
Handles all scheduled jobs and cron-like tasks
"""
import logging
from datetime import time as dtime
from telegram.ext import Application

from config import DAILY_REMINDER_TIME, NIGHTLY_QUIZ_TIME
from scheduler import (
    send_daily_checklist, send_nightly_quiz, send_weekly_summary,
    cleanup_old_data, send_reminder_to_inactive_users, send_motivation_message
)

logger = logging.getLogger(__name__)


def setup_scheduled_jobs(app: Application):
    """Setup all scheduled jobs with comprehensive error handling"""
    
    logger.info("⏰ Setting up scheduled jobs...")
    job_queue = app.job_queue
    
    # Define all scheduled jobs with their configurations
    scheduled_jobs = [
        {
            'func': send_daily_checklist,
            'schedule': 'daily',
            'time': DAILY_REMINDER_TIME,
            'name': 'daily_checklist',
            'description': f'Daily checklist at 08:00 VN ({DAILY_REMINDER_TIME} UTC)',
            'critical': True  # Critical job - should not fail
        },
        {
            'func': send_nightly_quiz,
            'schedule': 'daily', 
            'time': NIGHTLY_QUIZ_TIME,
            'name': 'nightly_quiz',
            'description': f'Nightly quiz at 20:00 VN ({NIGHTLY_QUIZ_TIME} UTC)',
            'critical': True  # Critical job
        },
        {
            'func': send_weekly_summary,
            'schedule': 'weekly',
            'time': dtime(hour=11, minute=0),
            'days': (6,),  # Sunday
            'name': 'weekly_summary',
            'description': 'Weekly summary on Sundays 18:00 VN (11:00 UTC)',
            'critical': False  # Optional job
        },
        {
            'func': send_reminder_to_inactive_users,
            'schedule': 'repeating',
            'interval': 259200,  # 3 days in seconds
            'first': dtime(hour=9, minute=0),
            'name': 'inactive_reminder',
            'description': 'Inactive user reminders every 3 days at 16:00 VN (09:00 UTC)',
            'critical': False  # Optional job
        },
        {
            'func': send_motivation_message,
            'schedule': 'daily',
            'time': dtime(hour=12, minute=0),
            'name': 'motivation_message',
            'description': 'Motivation messages at 19:00 VN (12:00 UTC)',
            'critical': False  # Optional job
        },
        {
            'func': cleanup_old_data,
            'schedule': 'weekly',
            'time': dtime(hour=2, minute=0),
            'days': (0,),  # Monday
            'name': 'data_cleanup',
            'description': 'Data cleanup on Mondays 02:00 UTC',
            'critical': False  # Maintenance job
        }
    ]
    
    # Track job setup results
    successful_jobs = 0
    critical_job_failures = 0
    
    # Setup each job
    for job_config in scheduled_jobs:
        try:
            success = _setup_single_job(job_queue, job_config)
            
            if success:
                logger.info(f"✅ {job_config['description']}")
                successful_jobs += 1
            else:
                logger.error(f"❌ Failed to setup: {job_config['description']}")
                if job_config['critical']:
                    critical_job_failures += 1
                    
        except Exception as e:
            logger.error(f"❌ Exception setting up {job_config['name']}: {e}")
            if job_config['critical']:
                critical_job_failures += 1
    
    # Log summary
    total_jobs = len(scheduled_jobs)
    logger.info(f"📊 Job setup summary: {successful_jobs}/{total_jobs} jobs configured successfully")
    
    if critical_job_failures > 0:
        logger.error(f"❌ {critical_job_failures} critical jobs failed to setup!")
        return False
    
    if successful_jobs == 0:
        logger.error("❌ No scheduled jobs were set up successfully!")
        return False
    
    logger.info("✅ Scheduled jobs setup completed")
    return True


def _setup_single_job(job_queue, job_config):
    """Setup a single scheduled job"""
    
    try:
        if job_config['schedule'] == 'daily':
            job_queue.run_daily(
                job_config['func'],
                time=job_config['time'],
                name=job_config['name']
            )
            
        elif job_config['schedule'] == 'weekly':
            # Use run_daily with custom logic for weekly
            from datetime import datetime, timedelta
            
            def weekly_wrapper(context):
                # Check if today matches the target weekday
                today = datetime.now().weekday()
                if today in job_config['days']:
                    return job_config['func'](context)
            
            job_queue.run_daily(
                weekly_wrapper,
                time=job_config['time'],
                name=job_config['name']
            )
            
        elif job_config['schedule'] == 'repeating':
            job_queue.run_repeating(
                job_config['func'],
                interval=job_config['interval'],
                first=job_config['first'],
                name=job_config['name']
            )
        else:
            logger.error(f"Unknown schedule type: {job_config['schedule']}")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Error setting up job {job_config['name']}: {e}")
        return False


def get_job_status(app: Application):
    """Get status of all scheduled jobs"""
    
    job_queue = app.job_queue
    jobs = job_queue.jobs()
    
    status = {
        'total_jobs': len(jobs),
        'jobs': []
    }
    
    for job in jobs:
        job_info = {
            'name': job.name,
            'next_run': job.next_t.isoformat() if job.next_t else None,
            'enabled': job.enabled,
            'interval': getattr(job, 'interval', None)
        }
        status['jobs'].append(job_info)
    
    return status


def pause_job(app: Application, job_name: str):
    """Pause a specific scheduled job"""
    
    try:
        job_queue = app.job_queue
        jobs = job_queue.get_jobs_by_name(job_name)
        
        if not jobs:
            logger.warning(f"Job '{job_name}' not found")
            return False
        
        for job in jobs:
            job.schedule_removal()
            
        logger.info(f"✅ Job '{job_name}' paused")
        return True
        
    except Exception as e:
        logger.error(f"Error pausing job '{job_name}': {e}")
        return False


def resume_job(app: Application, job_name: str, job_config: dict):
    """Resume a paused job"""
    try:
        job_queue = app.job_queue
        
        # Remove existing job if any
        jobs = job_queue.get_jobs_by_name(job_name)
        for job in jobs:
            job.schedule_removal()
        
        # Re-setup the job
        success = _setup_single_job(job_queue, job_config)
        
        if success:
            logger.info(f"✅ Job '{job_name}' resumed")
            return True
        else:
            logger.error(f"❌ Failed to resume job '{job_name}'")
            return False

    except Exception as e:
        logger.error(f"Error resuming job '{job_name}': {e}")
        return False


def run_job_immediately(app: Application, job_name: str):
    """Run a scheduled job immediately (for testing/debugging)"""
    try:
        job_queue = app.job_queue
        jobs = job_queue.get_jobs_by_name(job_name)
        
        if not jobs:
            logger.warning(f"Job '{job_name}' not found")
            return False
        
        # Run the first job found
        job = jobs[0]
        job_queue.run_once(job.callback, when=0, name=f"{job_name}_manual")
        
        logger.info(f"✅ Job '{job_name}' scheduled to run immediately")
        return True
        
    except Exception as e:
        logger.error(f"Error running job '{job_name}' immediately: {e}")
        return False


def print_schedule_summary():
    """Print a formatted schedule summary"""
    logger.info("=" * 60)
    logger.info("📅 SCHEDULED JOBS SUMMARY:")
    logger.info("=" * 60)
    logger.info("⏰ Daily checklist:      08:00 VN (01:00 UTC)")
    logger.info("🌙 Nightly quiz:         20:00 VN (13:00 UTC)")
    logger.info("📊 Weekly summary:       Sunday 18:00 VN (11:00 UTC)")
    logger.info("💤 Inactive reminders:   Every 3 days 16:00 VN (09:00 UTC)")
    logger.info("💪 Motivation messages:  Daily 19:00 VN (12:00 UTC)")  
    logger.info("🧹 Data cleanup:         Monday 02:00 UTC")
    logger.info("=" * 60)
    logger.info("🌍 Timezone: Vietnam (UTC+7)")
    logger.info("📝 All times shown in local Vietnam time unless noted")
    logger.info("=" * 60)