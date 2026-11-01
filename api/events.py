from fastapi import APIRouter, HTTPException, Depends
from typing import List
from models.schemas import EventCreate, EventResponse
from core.database import supabase
from api.auth import get_current_user, get_user_db

router = APIRouter()

def _config_to_dict(event: EventCreate):
    return event.config.model_dump(by_alias=True) if hasattr(event.config, 'model_dump') else event.config.dict(by_alias=True)

def _db_error(e: Exception) -> HTTPException:
    if "unique constraint" in str(e).lower() or "duplicate key" in str(e).lower():
        return HTTPException(status_code=400, detail="Slug already exists. Please choose a different one.")
    return HTTPException(status_code=500, detail=str(e))

@router.get("/", response_model=List[EventResponse])
def get_user_events(current_user = Depends(get_current_user), db = Depends(get_user_db)):
    try:
        data = db.table("events").select("*").eq("user_id", current_user.id).eq("is_active", True).execute()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return data.data

@router.get("/public/{slug}", response_model=EventResponse)
def get_public_event(slug: str):
    """
    Fetches an event by slug for public viewing. No auth required.
    """
    if not supabase:
        raise HTTPException(status_code=500, detail="Database client not configured")

    try:
        data = supabase.table("events").select("*").eq("slug", slug).eq("is_active", True).execute()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if len(data.data) == 0:
        raise HTTPException(status_code=404, detail="Event not found")
    return data.data[0]

@router.post("/", response_model=EventResponse)
def create_event(event: EventCreate, current_user = Depends(get_current_user), db = Depends(get_user_db)):
    try:
        data = db.table("events").insert({
            "user_id": current_user.id,
            "title": event.title,
            "slug": event.slug,
            "event_type": event.event_type,
            "is_active": True,
            "config": _config_to_dict(event)
        }).execute()
    except Exception as e:
        raise _db_error(e)

    if len(data.data) == 0:
        raise HTTPException(status_code=400, detail="Event creation failed")
    return data.data[0]

@router.put("/{event_id}", response_model=EventResponse)
def update_event(event_id: str, event: EventCreate, current_user = Depends(get_current_user), db = Depends(get_user_db)):
    try:
        data = db.table("events").update({
            "title": event.title,
            "slug": event.slug,
            "event_type": event.event_type,
            "config": _config_to_dict(event)
        }).eq("id", event_id).eq("user_id", current_user.id).execute()
    except Exception as e:
        raise _db_error(e)

    if len(data.data) == 0:
        raise HTTPException(status_code=404, detail="Event not found or unauthorized")
    return data.data[0]

@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: str, current_user = Depends(get_current_user), db = Depends(get_user_db)):
    try:
        data = db.table("events").select("*").eq("id", event_id).eq("user_id", current_user.id).execute()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if len(data.data) == 0:
        raise HTTPException(status_code=404, detail="Event not found")
    return data.data[0]

@router.delete("/{event_id}")
def delete_event(event_id: str, current_user = Depends(get_current_user), db = Depends(get_user_db)):
    try:
        # First check if it exists and belongs to the user
        check = db.table("events").select("id").eq("id", event_id).eq("user_id", current_user.id).execute()
        if not check.data:
            raise HTTPException(status_code=404, detail="Event not found or you do not have permission to delete it")

        # Perform the soft delete
        db.table("events").update({"is_active": False}).eq("id", event_id).eq("user_id", current_user.id).execute()

        return {"message": "Event deactivated successfully", "id": event_id}
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Delete error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
