from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routers import auth, workers, config

# Create tables (In production, use Alembic migrations)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Discord Personal Butler API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok"}

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(config.router, prefix="/config", tags=["config"])
app.include_router(workers.router, prefix="/workers", tags=["workers"])

