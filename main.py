import os
from datetime import datetime, timezone
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

def get_youtube_client():
    if not YOUTUBE_API_KEY:
        raise ValueError("Missing YOUTUBE_API_KEY environment variable.")
    return build("youtube", "v3", developerKey=YOUTUBE_API_KEY)

def search_brand_videos(brand_query, max_results=5):
    """
    FEED 1: Reactive Engine
    Finds recent or highly relevant videos explicitly mentioning the brand.
    """
    youtube = get_youtube_client()
    try:
        request = youtube.search().list(
            q=brand_query,
            part="id,snippet",
            type="video",
            maxResults=max_results,
            order="relevance"
        )
        response = request.execute()
        
        video_ids = [item["id"]["videoId"] for item in response.get("items", []) if "videoId" in item["id"]]
        if not video_ids:
            return []

        stats_request = youtube.videos().list(
            part="statistics,snippet",
            id=",".join(video_ids)
        )
        stats_response = stats_request.execute()
        
        brand_videos = []
        for item in stats_response.get("items", []):
            stats = item.get("statistics", {})
            brand_videos.append({
                "video_id": item["id"],
                "title": item["snippet"]["title"],
                "channel_title": item["snippet"]["channelTitle"],
                "views": int(stats.get("viewCount", 0)),
                "comments_count": int(stats.get("commentCount", 0)),
                "published_at": item["snippet"]["publishedAt"]
            })
        return brand_videos
    except HttpError as e:
        print(f"Error fetching brand videos: {e}")
        return []

def get_trending_videos(region_code="KE", max_results=10):
    """
    FEED 2: Proactive Trend Surfing Engine
    Pulls the absolute hottest videos in the region and calculates view velocity.
    Cost: 1 quota unit (uses youtube.videos.list with chart='mostPopular').
    """
    youtube = get_youtube_client()
    try:
        # Pulls the current trending charts for Kenya directly
        request = youtube.videos().list(
            chart="mostPopular",
            regionCode=region_code,
            part="id,snippet,statistics",
            maxResults=max_results
        )
        response = request.execute()
        
        trending_opportunities = []
        now = datetime.now(timezone.utc)
        
        for item in response.get("items", []):
            stats = item.get("statistics", {})
            view_count = int(stats.get("viewCount", 0))
            
            # Parse publish time to calculate age in hours
            pub_time_str = item["snippet"]["publishedAt"].replace("Z", "+00:00")
            published_at = datetime.fromisoformat(pub_time_str)
            
            age_in_hours = (now - published_at).total_seconds() / 3600.0
            if age_in_hours <= 0:
                age_in_hours = 0.1  # Prevent division by zero for brand new uploads
                
            # Velocity = Views per hour
            velocity_score = round(view_count / age_in_hours)
            
            trending_opportunities.append({
                "video_id": item["id"],
                "title": item["snippet"]["title"],
                "channel_title": item["snippet"]["channelTitle"],
                "views": view_count,
                "comments_count": int(stats.get("commentCount", 0)),
                "age_hours": round(age_in_hours, 1),
                "velocity_views_per_hour": velocity_score
            })
            
        # Sort by the fastest moving videos first
        trending_opportunities.sort(key=lambda x: x["velocity_views_per_hour"], reverse=True)
        return trending_opportunities
        
    except HttpError as e:
        print(f"Error fetching regional trends: {e}")
        return []

# --- Comprehensive Pipeline Test ---
if __name__ == "__main__":
    print("==================================================")
    print("🚀 TESTING PIPELINE ENGINES")
    print("==================================================")
    
    # Test Feed 1
    brand = "Safaricom"
    print(f"\n📡 RUNNING FEED 1: Brand Mention Radar for '{brand}'...")
    brand_results = search_brand_videos(brand, max_results=3)
    for v in brand_results:
        print(f" -> [Brand Mention] {v['title']} | Channel: {v['channel_title']} | {v['views']:,} views")
        
    # Test Feed 2
    print(f"\n🌊 RUNNING FEED 2: Trend Surfing Radar (Kenya Charts)...")
    trend_results = get_trending_videos(region_code="KE", max_results=5)
    for t in trend_results:
        print(f" -> [💥 VELOCITY: {t['velocity_views_per_hour']:,} v/hr] {t['title']} ({t['age_hours']} hrs old) | Total Views: {t['views']:,}")