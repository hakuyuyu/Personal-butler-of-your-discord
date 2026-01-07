import subprocess
import os
import signal
import sys
from typing import Dict, Optional
import psutil
from sqlalchemy.orm import Session
from ..models.worker import WorkerStatus
from ..models.config import UserConfig

# Global registry of running processes (in-memory)
# In production with multiple API workers, this needs to be Redis/DB based
# For single instance API, this dict is fine.
_running_processes: Dict[int, subprocess.Popen] = {}

class WorkerManager:
    @staticmethod
    def get_status(user_id: int, db: Session) -> str:
        worker = db.query(WorkerStatus).filter(WorkerStatus.user_id == user_id).first()
        if not worker:
            return "stopped"
            
        # Check if process is actually running
        if worker.pid:
            if psutil.pid_exists(worker.pid):
                return "running"
            else:
                # Process died unexpectedly
                worker.status = "stopped"
                worker.pid = None
                db.commit()
                return "stopped"
        
        return worker.status

    @staticmethod
    def start_worker(user_id: int, db: Session) -> Dict:
        # 1. Get User Config
        config = db.query(UserConfig).filter(UserConfig.user_id == user_id).first()
        if not config:
            raise ValueError("Configuration not found. Please save settings first.")
            
        # 2. Check if already running
        status = WorkerManager.get_status(user_id, db)
        if status == "running":
            return {"status": "already_running"}
            
        # 3. Prepare Environment
        env = os.environ.copy()
        
        # Inject user-specific config into ENV
        # Note: In real app, decrypt discord_token_encrypted
        env["DISCORD_BOT_TOKEN"] = config.discord_token_encrypted 
        
        env["TELEGRAM_REGULAR_BOT_TOKEN"] = config.telegram_regular_token or ""
        env["TELEGRAM_REGULAR_CHAT_ID"] = config.telegram_regular_chat_id or ""
        env["TELEGRAM_PREMIUM_BOT_TOKEN"] = config.telegram_premium_token or ""
        env["TELEGRAM_PREMIUM_CHAT_ID"] = config.telegram_premium_chat_id or ""
        
        # Parse JSON string fields to comma-separated for simple env var usage if needed
        # Or rely on the code to handle JSON strings if we modified it. 
        # The original code expects comma-separated strings for some env vars.
        # implementation_plan.md said "config.py modified for multi-user".
        # For now let's assume we pass raw strings or fix it in the worker code.
        
        env["DISCORD_CHANNEL_IDS"] = config.alert_channel_ids.replace("[","").replace("]","").replace('"',"")
        env["DISCORD_TICKER_CHANNEL_IDS"] = config.ticker_channel_ids.replace("[","").replace("]","").replace('"',"")
        env["DISCORD_VIP_USER_IDS"] = config.vip_user_ids.replace("[","").replace("]","").replace('"',"")
        
        if config.gemini_api_key:
             env["GEMINI_API_KEY"] = config.gemini_api_key
             env["ENABLE_ENRICHMENT"] = "true" if config.enable_enrichment else "false"

        # 4. Start Subprocess
        # Path to worker/main.py
        worker_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../worker_template/main.py"))
        
        # Use the same python interpreter
        python_exe = sys.executable
        
        try:
            # shell=False is safer, list of args
            process = subprocess.Popen(
                [python_exe, worker_path],
                env=env,
                stdout=subprocess.DEVNULL, # TODO: Redirect to log file per user
                stderr=subprocess.DEVNULL,
                cwd=os.path.dirname(worker_path) # Run from worker dir
            )
            
            _running_processes[user_id] = process
            
            # 5. Update DB
            worker_record = db.query(WorkerStatus).filter(WorkerStatus.user_id == user_id).first()
            if not worker_record:
                worker_record = WorkerStatus(user_id=user_id)
                db.add(worker_record)
                
            worker_record.status = "running"
            worker_record.pid = process.pid
            worker_record.started_at = func.now()
            db.commit()
            
            return {"status": "started", "pid": process.pid}
            
        except Exception as e:
            raise RuntimeError(f"Failed to start worker: {e}")

    @staticmethod
    def stop_worker(user_id: int, db: Session) -> Dict:
        # 1. Check if running
        worker_record = db.query(WorkerStatus).filter(WorkerStatus.user_id == user_id).first()
        if not worker_record or not worker_record.pid:
            return {"status": "not_running"}
            
        pid = worker_record.pid
        
        try:
            # Clean up process object if exists
            if user_id in _running_processes:
                _running_processes[user_id].terminate()
                del _running_processes[user_id]
            
            # Ensure it's dead by PID
            if psutil.pid_exists(pid):
                os.kill(pid, signal.SIGTERM)
                
            worker_record.status = "stopped"
            worker_record.pid = None
            db.commit()
            
            return {"status": "stopped"}
            
        except Exception as e:
            # Even if it fails, mark as stopped if PID doesn't exist
            if not psutil.pid_exists(pid):
                worker_record.status = "stopped"
                worker_record.pid = None
                db.commit()
                return {"status": "stopped_force"}
            raise e
from sqlalchemy.sql import func
