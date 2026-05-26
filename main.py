from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.events import router as events_router
from api.auth import router as auth_router
from api.admin import router as admin_router

app = FastAPI(title="SaaS Headless Event Experience Builder API")

origins = [
    "http://localhost:5173",
    
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def health_check():
    return {
        "status": "ok", 
        "message": "Headless Event Experience Builder API is running."
    }

# Include the API routers
app.include_router(events_router, prefix="/api/events")
app.include_router(auth_router, prefix="/api")
app.include_router(admin_router, prefix="/api")

app.include_router(events_router, prefix="/api/events")
