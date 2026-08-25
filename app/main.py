from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.core.database import connect_to_db, close_db, engine
from app.api.routes import auth, users, issues, rewards, warriors, events

# Lifespan context manager (replaces on_event)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("\n🚀 APP STARTING...")
    await connect_to_db()
    print("✅ APP READY!\n")
    yield
    # Shutdown
    await close_db()

app = FastAPI(
    title="Tankas API", 
    version="2.0.0",
    lifespan=lifespan  # Use lifespan instead of on_event
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
from app.api.routes import auth, users
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(issues.router, prefix="/api/issues", tags=["issues"])
app.include_router(rewards.router, prefix="/api/rewards", tags=["rewards"])
app.include_router(warriors.router, prefix="/api/warriors", tags=["warriors"])
app.include_router(events.router, prefix="/api/events", tags=["events"])

@app.get("/health")
async def health():
    return {
        "status": "ok", 
        "database": "connected" if engine else "not connected"
    }
