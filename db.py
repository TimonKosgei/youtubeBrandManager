import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from dotenv import load_dotenv

load_dotenv()
# Load your MongoDB URI from environment variables (defaults to local if not set)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = "brand_radar_db"

def get_db_client():
    """Initializes and tests the MongoDB client link."""
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        # Force a connection check
        client.server_info()
        return client
    except ConnectionFailure:
        print("❌ Could not connect to MongoDB. Make sure your MongoDB service is running.")
        return None

def save_comments_to_db(comments, video_metadata):
    """
    Saves a list of comments into MongoDB.
    Uses upsert (update if exists, insert if new) based on comment_id.
    """
    client = get_db_client()
    if not client:
        return 0
        
    db = client[DB_NAME]
    comments_collection = db["youtube_comments"]
    
    saved_count = 0
    for comment in comments:
        # Combine comment data with the source video context
        document = {
            "comment_id": comment["comment_id"],
            "author": comment["author"],
            "text": comment["text"],
            "like_count": comment["like_count"],
            "published_at": comment["published_at"],
            "video_id": video_metadata["video_id"],
            "video_title": video_metadata["title"],
            # We add a flag so agent.py knows what hasn't been analyzed yet
            "processed_by_ai": False, 
            "analysis": None
        }
        
        # Upsert operation: query by unique comment_id
        result = comments_collection.update_one(
            {"comment_id": comment["comment_id"]},
            {"$set": document},
            upsert=True
        )
        
        if result.upserted_id or result.modified_count > 0:
            saved_count += 1
            
    return saved_count