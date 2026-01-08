from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routers import auth, workers, config

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Discord Personal Butler API",
    description="Backend for Option B2 (User-run Worker) deployment model",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok", "version": "1.0.0"}

# Mount routers per spec Section 8
app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(config.router, prefix="", tags=["Config"])  # /telegram, /discord_sources, /config/worker
app.include_router(workers.router, prefix="/workers", tags=["Workers"])
