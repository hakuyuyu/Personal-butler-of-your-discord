from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import User, Worker
from .. import schemas
from ..dependencies import get_current_user, get_worker_from_key
from ..auth_utils import generate_api_key

router = APIRouter()


# ============ User Endpoints (JWT Auth) ============

@router.post("/", response_model=schemas.WorkerKeyResponse)
async def create_worker(
    data: schemas.WorkerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new worker and return API key (shown only once)."""
    plain_key, hashed_key = generate_api_key()
    
    worker = Worker(
        user_id=current_user.id,
        name=data.name,
        api_key_hash=hashed_key,
        status="inactive"
    )
    db.add(worker)
    db.commit()
    db.refresh(worker)
    
    return {
        "id": worker.id,
        "name": worker.name,
        "api_key": plain_key  # Only returned on creation
    }


@router.get("/", response_model=List[schemas.WorkerResponse])
async def list_workers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all workers for current user."""
    workers = db.query(Worker).filter(Worker.user_id == current_user.id).all()
    return workers


@router.delete("/{worker_id}")
async def revoke_worker(
    worker_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Revoke a worker's API key."""
    worker = db.query(Worker).filter(
        Worker.id == worker_id,
        Worker.user_id == current_user.id
    ).first()
    
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    
    db.delete(worker)
    db.commit()
    return {"message": "Worker revoked"}


# ============ Worker Endpoints (API Key Auth) ============

@router.post("/{worker_id}/heartbeat")
async def worker_heartbeat(
    worker_id: int,
    data: schemas.WorkerHeartbeat,
    db: Session = Depends(get_db),
    worker: Worker = Depends(get_worker_from_key)
):
    """Worker sends heartbeat to update status."""
    if worker.id != worker_id:
        raise HTTPException(status_code=403, detail="Worker ID mismatch")
    
    worker.status = data.status
    worker.last_seen_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Heartbeat received", "worker_id": worker.id}


@router.post("/{worker_id}/events")
async def worker_events(
    worker_id: int,
    db: Session = Depends(get_db),
    worker: Worker = Depends(get_worker_from_key)
):
    """Worker reports events (errors, counts). Optional for MVP."""
    if worker.id != worker_id:
        raise HTTPException(status_code=403, detail="Worker ID mismatch")
    
    # TODO: Store events in a separate table for observability
    return {"message": "Events received"}
