import uuid
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.db.models.user_preference import UserPreference
from app.schemas.preference import UserPreferenceUpdate
from app.schemas.user import UserCreate


def _utcnow() -> datetime:
    """Return current naive UTC datetime for PostgreSQL timestamp without time zone."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class UserService:
    @staticmethod
    async def create_user(db: AsyncSession, user_in: UserCreate) -> User:
        """Create a new user and initialize default matching preferences."""
        res = await db.execute(select(User).where(User.email == user_in.email))
        existing = res.scalars().first()
        if existing:
            return existing

        now = _utcnow()
        new_user = User(
            id=uuid.uuid4(),
            name=user_in.name,
            email=user_in.email,
            created_at=now,
            updated_at=now,
        )
        db.add(new_user)
        await db.flush()
        await db.refresh(new_user)

        # Seed default preferences
        default_pref = UserPreference(
            user_id=new_user.id,
            target_roles=["Software Engineer", "Machine Learning Engineer", "Backend Developer"],
            target_skills=["Python", "SQL", "Docker", "Machine Learning"],
            preferred_locations=["Remote", "Bengaluru"],
            experience_levels=["intern", "entry", "mid"],
            opportunity_types=["job", "internship", "hackathon"],
            remote_preference="any",
            minimum_match_score=70.0,
            created_at=now,
            updated_at=now,
        )
        db.add(default_pref)
        await db.flush()

        return new_user

    @staticmethod
    async def list_users(db: AsyncSession) -> list[User]:
        """Fetch all users."""
        result = await db.execute(select(User).order_by(User.created_at.asc()))
        return list(result.scalars().all())

    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: UUID) -> Optional[User]:
        """Fetch user by ID."""
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalars().first()

    @staticmethod
    async def get_user_preferences(db: AsyncSession, user_id: UUID) -> Optional[UserPreference]:
        """Fetch preferences for a given user."""
        result = await db.execute(select(UserPreference).where(UserPreference.user_id == user_id))
        return result.scalars().first()

    @staticmethod
    async def upsert_user_preferences(
        db: AsyncSession,
        user_id: UUID,
        pref_in: UserPreferenceUpdate,
    ) -> Optional[UserPreference]:
        """Create or update user preferences."""
        user = await UserService.get_user_by_id(db, user_id)
        if not user:
            return None

        pref = await UserService.get_user_preferences(db, user_id)
        now = _utcnow()

        if pref:
            if pref_in.target_roles is not None:
                pref.target_roles = pref_in.target_roles
            if pref_in.target_skills is not None:
                pref.target_skills = pref_in.target_skills
            if pref_in.preferred_locations is not None:
                pref.preferred_locations = pref_in.preferred_locations
            if pref_in.experience_levels is not None:
                pref.experience_levels = pref_in.experience_levels
            if pref_in.opportunity_types is not None:
                pref.opportunity_types = pref_in.opportunity_types
            if pref_in.remote_preference is not None:
                pref.remote_preference = pref_in.remote_preference
            if pref_in.minimum_match_score is not None:
                pref.minimum_match_score = pref_in.minimum_match_score
            pref.updated_at = now
        else:
            pref = UserPreference(
                user_id=user_id,
                target_roles=pref_in.target_roles or [],
                target_skills=pref_in.target_skills or [],
                preferred_locations=pref_in.preferred_locations or [],
                experience_levels=pref_in.experience_levels or [],
                opportunity_types=pref_in.opportunity_types or [],
                remote_preference=pref_in.remote_preference or "any",
                minimum_match_score=pref_in.minimum_match_score,
                created_at=now,
                updated_at=now,
            )
            db.add(pref)

        await db.flush()
        await db.refresh(pref)
        return pref

