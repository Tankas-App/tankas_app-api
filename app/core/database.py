from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import settings

Base = declarative_base()

print(f"\n📍 DATABASE_URL from config: {settings.database_url[:50]}..." if settings.database_url else "❌ NO DATABASE_URL")

if not settings.database_url:
    print("❌ FATAL: DATABASE_URL is empty!")
    engine = None
else:
    try:
        # Convert to async and REMOVE sslmode from URL
        async_url = settings.database_url.replace("postgresql://", "postgresql+asyncpg://")
        # Remove sslmode if it exists
        async_url = async_url.split("?")[0]
        
        print(f"🔗 Creating engine...")
        
        engine = create_async_engine(
            async_url,
            echo=False,
            pool_size=5,
            max_overflow=0,
        )
        print("✅ Engine created!")
    except Exception as e:
        print(f"❌ Engine creation failed: {e}")
        engine = None

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
) if engine else None

async def get_db():
    """Get DB session"""
    if not engine:
        raise Exception("Database engine not initialized")
    async with AsyncSessionLocal() as session:
        yield session

async def connect_to_db():
    """Test connection"""
    if not engine:
        print("⚠️  Skipping DB - engine is None")
        return
    
    try:
        print("🔄 Testing database connection...")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("✅ DATABASE CONNECTED!")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print(f"   Continuing without database...")

async def close_db():
    """Close connection"""
    if engine:
        await engine.dispose()
        print("✅ Database closed")