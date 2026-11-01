from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

class DynamicEventConfig(BaseModel):
    """
    Validates the incoming JSON structure for the dynamic event.
    The structure is fully dynamic to allow headless blocks.
    """
    theme: Optional[Any] = None
    blocks: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    principals: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    global_config: Optional[Dict[str, Any]] = Field(default_factory=dict, alias="global")
    
    class Config:
        # allow extra dynamic fields
        extra = "allow"
        populate_by_name = True

class EventCreate(BaseModel):
    title: str
    slug: str
    event_type: str = "wedding" 
    config: DynamicEventConfig

class EventResponse(BaseModel):
    id: str
    user_id: str
    title: str
    slug: str
    event_type: str
    config: DynamicEventConfig
    is_active: bool = True
    created_at: str
