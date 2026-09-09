from app.schemas.user import UserBase, UserCreate, UserRead
from app.schemas.source import SourceBase, SourceCreate, SourceUpdate, SourceRead
from app.schemas.opportunity import (
    OpportunityBase,
    OpportunityCreate,
    OpportunityRead,
    OpportunityListResponse,
    OpportunityIngestResult,
)
from app.schemas.preference import (
    UserPreferenceBase,
    UserPreferenceCreate,
    UserPreferenceUpdate,
    UserPreferenceRead,
)
from app.schemas.notification import (
    NotificationBase,
    NotificationCreate,
    NotificationRead,
)
from app.schemas.ingestion import IngestionSummary

__all__ = [
    "UserBase",
    "UserCreate",
    "UserRead",
    "SourceBase",
    "SourceCreate",
    "SourceUpdate",
    "SourceRead",
    "OpportunityBase",
    "OpportunityCreate",
    "OpportunityRead",
    "OpportunityListResponse",
    "OpportunityIngestResult",
    "UserPreferenceBase",
    "UserPreferenceCreate",
    "UserPreferenceUpdate",
    "UserPreferenceRead",
    "NotificationBase",
    "NotificationCreate",
    "NotificationRead",
    "IngestionSummary",
]
