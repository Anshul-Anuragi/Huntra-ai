from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.schemas.preference import UserPreferenceRead, UserPreferenceUpdate
from app.schemas.user import UserCreate, UserRead
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users & Preferences"])


@router.get(
    "",
    response_model=list[UserRead],
    summary="List Users",
)
async def list_users(
    db: AsyncSession = Depends(get_db),
) -> list[UserRead]:
    """Retrieve all users."""
    users = await UserService.list_users(db)
    return [UserRead.model_validate(u) for u in users]


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register New User",
)
async def create_user(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """Create a new candidate user profile with default preferences."""
    user = await UserService.create_user(db, user_in)
    return UserRead.model_validate(user)


@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="Get User Profile",
)
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """Retrieve user profile by UUID."""
    user = await UserService.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )
    return UserRead.model_validate(user)


@router.get(
    "/{user_id}/preferences",
    response_model=UserPreferenceRead,
    summary="Get User Preferences",
)
async def get_user_preferences(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> UserPreferenceRead:
    """Retrieve matching criteria preferences for a user."""
    user = await UserService.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    pref = await UserService.get_user_preferences(db, user_id)
    if not pref:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No preferences found for user ID {user_id}.",
        )
    return UserPreferenceRead.model_validate(pref)


@router.put(
    "/{user_id}/preferences",
    response_model=UserPreferenceRead,
    summary="Create or Update User Preferences",
)
async def update_user_preferences(
    user_id: UUID,
    pref_in: UserPreferenceUpdate,
    db: AsyncSession = Depends(get_db),
) -> UserPreferenceRead:
    """Create or update opportunity matching preferences for a user."""
    pref = await UserService.upsert_user_preferences(db, user_id, pref_in)
    if not pref:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )
    return UserPreferenceRead.model_validate(pref)

