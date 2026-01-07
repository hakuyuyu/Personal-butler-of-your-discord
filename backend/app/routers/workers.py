from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.user import User
from ..services.worker_manager import WorkerManager
from ..dependencies import get_current_user

router = APIRouter()

@router.post("/start")
async def start_worker(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        result = WorkerManager.start_worker(current_user.id, db)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/stop")
async def stop_worker(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        result = WorkerManager.stop_worker(current_user.id, db)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status")
async def get_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    status = WorkerManager.get_status(current_user.id, db)
    return {"status": status}
