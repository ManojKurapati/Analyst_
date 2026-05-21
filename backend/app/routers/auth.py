"""Auth router — placeholder wiring for FastAPI-Users.

Real implementation will register the FastAPI-Users routers for:
  - /auth/jwt/login
  - /auth/jwt/logout
  - /auth/register
  - /auth/google/authorize, /auth/google/callback
  - /users/me

For now this stub exposes /me returning anonymous identity so the frontend can
develop against the shape without auth being fully wired.
"""
from fastapi import APIRouter

router = APIRouter()


@router.get("/me")
async def me() -> dict:
    return {"id": None, "email": None, "is_anonymous": True}


@router.post("/login")
async def login() -> dict:
    return {"detail": "Auth not yet implemented — placeholder route"}


@router.post("/register")
async def register() -> dict:
    return {"detail": "Auth not yet implemented — placeholder route"}


@router.post("/logout")
async def logout() -> dict:
    return {"detail": "Auth not yet implemented — placeholder route"}
