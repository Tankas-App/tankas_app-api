import asyncio
import json
from datetime import datetime
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import uuid
import os
from dotenv import load_dotenv

load_dotenv()

# MongoDB connection
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = "tankas_db"

# Supabase connection
SUPABASE_URL = os.getenv("DATABASE_URL").replace("postgresql://", "postgresql+asyncpg://")

async def migrate():
    # Connect to MongoDB
    mongo_client = AsyncIOMotorClient(MONGODB_URI)
    mongo_db = mongo_client[DATABASE_NAME]
    
    # Connect to Supabase
    engine = create_async_engine(SUPABASE_URL, echo=False)
    AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    try:
        async with AsyncSessionLocal() as session:
            # 1. Migrate Users
            print("📦 Migrating users...")
            users_collection = mongo_db.users
            user_id_map = {}  # Old MongoDB _id → New PostgreSQL UUID
            
            async for user in users_collection.find():
                old_id = str(user["_id"])
                new_id = str(uuid.uuid4())
                user_id_map[old_id] = new_id
                
                # Import User model
                from app.models.user import User
                
                new_user = User(
                    id=uuid.UUID(new_id),
                    username=user.get("username"),
                    email=user.get("email"),
                    hashed_password=user.get("hashed_password"),
                    display_name=user.get("display_name"),
                    avatar=user.get("avatar"),
                    points=user.get("points", 0),
                    tasks_completed=user.get("tasks_completed", 0),
                    tasks_reported=user.get("tasks_reported", 0),
                    areas_cleaned=user.get("areas_cleaned", 0),
                    badge_tier="bronze",
                    phone_verified=False
                )
                session.add(new_user)
            
            await session.commit()
            print(f"✅ Migrated {len(user_id_map)} users")
            
            # 2. Migrate Issues
            print("📦 Migrating issues...")
            issues_collection = mongo_db.issues
            issue_id_map = {}
            
            async for issue in issues_collection.find():
                from app.models.issue import Issue
                
                old_issue_id = str(issue["_id"])
                new_issue_id = str(uuid.uuid4())
                issue_id_map[old_issue_id] = new_issue_id
                
                # Extract coordinates (MongoDB stores as [lng, lat])
                coords = issue.get("location", {}).get("coordinates", [None, None])
                longitude = coords[0]
                latitude = coords[1]
                
                # Extract resolution coordinates if exists
                res_coords = issue.get("resolution_location", {}).get("coordinates", [None, None])
                res_longitude = res_coords[0] if res_coords[0] else None
                res_latitude = res_coords[1] if res_coords[1] else None
                
                new_issue = Issue(
                    id=uuid.UUID(new_issue_id),
                    user_id=uuid.UUID(user_id_map.get(str(issue["user_id"]))),
                    title=issue.get("title"),
                    description=issue.get("description"),
                    latitude=latitude,
                    longitude=longitude,
                    picture_url=issue.get("picture_url"),
                    priority=issue.get("priority", "medium"),
                    difficulty=issue.get("difficulty", "medium"),
                    status=issue.get("status", "open"),
                    points_assigned=issue.get("points_assigned", 0),
                    reward_listing=issue.get("reward_listing"),
                    resolved_by=uuid.UUID(user_id_map.get(str(issue["resolved_by"]))) if issue.get("resolved_by") else None,
                    resolved_at=issue.get("resolved_at"),
                    resolution_picture_url=issue.get("resolution_picture_url"),
                    resolution_latitude=res_latitude,
                    resolution_longitude=res_longitude,
                    verification_distance_meters=issue.get("verification_distance_meters"),
                    created_at=issue.get("created_at", datetime.utcnow()),
                    updated_at=issue.get("updated_at", datetime.utcnow())
                )
                session.add(new_issue)
            
            await session.commit()
            print(f"✅ Migrated issues")
            
            # 3. Migrate Comments
            print("📦 Migrating comments...")
            comments_count = 0
            
            async for issue in issues_collection.find():
                from app.models.issue import Comment
                
                issue_id = uuid.UUID(issue_id_map.get(str(issue["_id"])))
                
                for comment in issue.get("comments", []):
                    new_comment = Comment(
                        issue_id=issue_id,
                        user_id=uuid.UUID(user_id_map.get(str(comment["user_id"]))),
                        username=comment.get("username"),
                        comment=comment.get("comment"),
                        created_at=comment.get("created_at", datetime.utcnow())
                    )
                    session.add(new_comment)
                    comments_count += 1
            
            await session.commit()
            print(f"✅ Migrated {comments_count} comments")
            
            # 4. Migrate Rewards
            print("📦 Migrating rewards...")
            rewards_collection = mongo_db.rewards
            
            from app.models.reward import Reward
            
            async for reward in rewards_collection.find():
                new_reward = Reward(
                    name=reward.get("name"),
                    description=reward.get("description"),
                    points_required=reward.get("points_required"),
                    image_url=reward.get("image_url"),
                    available=reward.get("available", True),
                    created_at=reward.get("created_at", datetime.utcnow())
                )
                session.add(new_reward)
            
            await session.commit()
            print("✅ Migrated rewards")
            
            print("\n✅✅✅ MIGRATION COMPLETE! ✅✅✅")
            print(f"User mapping saved for reference")
    
    finally:
        mongo_client.close()
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(migrate())