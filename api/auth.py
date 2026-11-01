from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from models.user import UserCreate, UserLogin, Token
from core.database import supabase, new_client, user_client

router = APIRouter(prefix="/auth", tags=["Auth"])
security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Validates the bearer token with Supabase and returns the user object.
    """
    token = credentials.credentials
    if not supabase:
        raise HTTPException(status_code=500, detail="Database connection not configured")

    try:
        # Passing the token explicitly validates it without storing a session on the shared client
        user = supabase.auth.get_user(token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}"
        )
    if not user or not user.user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    return user.user

def get_user_db(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Returns a Supabase client scoped to the caller's token for this request only.
    """
    if not supabase:
        raise HTTPException(status_code=500, detail="Database connection not configured")
    return user_client(credentials.credentials)

@router.post("/signup")
def signup(user_data: UserCreate):
    if not supabase:
        raise HTTPException(status_code=500, detail="Database connection not configured")

    try:
        response = new_client().auth.sign_up({
            "email": user_data.email,
            "password": user_data.password
        })
        if not response.session:
            return JSONResponse(
                status_code=status.HTTP_202_ACCEPTED,
                content={"message": "Signup successful! Please check your email to verify your account."}
            )

        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type": "bearer",
            "user_id": response.user.id
        }
    except Exception as e:
        print(f"Signup error: {str(e)}")
        # Provide a more helpful message if it's a known Supabase error
        detail = str(e)
        if "Database error saving new user" in detail:
            detail = "Database error during signup. This usually happens if a Supabase Trigger (like a profile creator) is failing. Please check your Supabase logs."
        raise HTTPException(status_code=400, detail=detail)

@router.post("/login")
def login(user_data: UserLogin):
    if not supabase:
        raise HTTPException(status_code=500, detail="Database connection not configured")

    try:
        response = new_client().auth.sign_in_with_password({
            "email": user_data.email,
            "password": user_data.password
        })
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type": "bearer",
            "user_id": response.user.id
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

@router.post("/refresh")
def refresh_token(data: dict):
    if not supabase:
        raise HTTPException(status_code=500, detail="Database connection not configured")

    refresh_token = data.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=400, detail="Refresh token is required")

    try:
        response = new_client().auth.refresh_session(refresh_token)
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type": "bearer",
            "user_id": response.user.id
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

@router.get("/me")
def get_me(current_user = Depends(get_current_user), db = Depends(get_user_db)):
    # Try to get extra info from profiles table
    try:
        profile = db.table("profiles").select("*").eq("id", current_user.id).execute()
        full_name = profile.data[0].get("full_name") if profile.data else None
    except Exception:
        full_name = None

    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": full_name,
        "created_at": current_user.created_at
    }

@router.put("/me")
def update_me(data: dict, current_user = Depends(get_current_user), db = Depends(get_user_db)):
    full_name = data.get("full_name")
    if not full_name:
        raise HTTPException(status_code=400, detail="full_name is required")

    try:
        # Update profiles table
        db.table("profiles").upsert({
            "id": current_user.id,
            "full_name": full_name,
            "updated_at": "now()"
        }).execute()

        return {"message": "Profile updated successfully", "full_name": full_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
