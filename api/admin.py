from fastapi import APIRouter, HTTPException, Depends
from typing import List
from models.schemas import EventResponse
from core.database import supabase
from api.auth import get_current_user

router = APIRouter(prefix="/admin", tags=["Admin"])

def check_admin_access(current_user = Depends(get_current_user)):
    # Safely get metadata and email
    metadata = getattr(current_user, 'user_metadata', {}) or {}
    email = getattr(current_user, 'email', '')
    
    print(f"Checking admin access for: {email}")
    is_admin = metadata.get("is_admin", False)
    
    # Development override
    if email == "admin@wedding.com":
        is_admin = True
        
    if not is_admin:
        print(f"Access denied for {email}. Metadata: {metadata}")
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

@router.get("/events", response_model=List[EventResponse])
def get_all_events(admin_user = Depends(check_admin_access)):
    """
    Super-route to see ALL events, including soft-deleted ones.
    """
    try:
        data = supabase.table("events").select("*").order("created_at", desc=True).execute()
        return data.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
def get_platform_stats(admin_user = Depends(check_admin_access)):
    """
    Get high-level analytics for the admin dashboard.
    """
    try:
        data = supabase.table("events").select("event_type, is_active").execute()
        
        stats = {
            "total_events": len(data.data),
            "active_events": len([d for d in data.data if d['is_active']]),
            "deleted_events": len([d for d in data.data if not d['is_active']]),
            "by_type": {}
        }
        
        for d in data.data:
            t = d['event_type']
            stats["by_type"][t] = stats["by_type"].get(t, 0) + 1
            
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/events/{event_id}/restore")
def restore_event(event_id: str, admin_user = Depends(check_admin_access)):
    """
    Restore a soft-deleted event.
    """
    try:
        data = supabase.table("events").update({"is_active": True}).eq("id", event_id).execute()
        return {"message": "Event restored successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
