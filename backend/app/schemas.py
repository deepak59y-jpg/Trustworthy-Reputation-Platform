from enum import Enum

from pydantic import BaseModel, Field, UUID4
from datetime import datetime


class EndorsementCreatePayload(BaseModel):
    source_user_id: UUID4 = Field(..., description="The UUID of the endorsing peer user.")
    target_user_id: UUID4 = Field(..., description="The UUID of the user receiving the trust endorsement.")
    stake_weight: float = Field(..., ge=0.0, le=1.0, description="Reputation allocation bounded between 0.0 and 1.0.")

    class Config:
        frozen = True


class MilestoneCreatePayload(BaseModel):
    client_id: UUID4 = Field(..., description="The initiator user UUID acting as the contract client.")
    provider_id: UUID4 = Field(..., description="The target user UUID executing the milestone deliverables.")
    title: str = Field(..., min_length=3, max_length=120)
    deadline: datetime = Field(..., description="Future-bound absolute UTC expiration threshold.")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MilestoneStatus(str, Enum):
    PROPOSED = "Proposed"
    ACTIVE = "Active"
    DELIVERED = "Delivered"
    MISSED = "Missed"
    DISPUTED = "Disputed"


# Allowed state machine transitions: Proposed -> Active -> Delivered -> Missed/Disputed
MILESTONE_TRANSITIONS: dict[MilestoneStatus, set[MilestoneStatus]] = {
    MilestoneStatus.PROPOSED: {MilestoneStatus.ACTIVE},
    MilestoneStatus.ACTIVE: {MilestoneStatus.DELIVERED, MilestoneStatus.MISSED, MilestoneStatus.DISPUTED},
    MilestoneStatus.DELIVERED: {MilestoneStatus.DISPUTED},
    MilestoneStatus.MISSED: set(),
    MilestoneStatus.DISPUTED: set(),
}


class MilestoneUpdateStatusPayload(BaseModel):
    new_status: MilestoneStatus = Field(..., description="Target status for the state machine transition.")


class MilestoneResponse(BaseModel):
    id: str
    title: str
    deadline: datetime
    status: MilestoneStatus
    client_id: UUID4
    provider_id: UUID4
    role: str | None = Field(None, description="Role of the queried user on this milestone: Provider or Client.")
    submitted_at: datetime | None = None
    on_time: bool | None = None


class UserRegisterPayload(BaseModel):
    username: str = Field(..., min_length=3, max_length=40)
    password: str = Field(..., min_length=8, max_length=200)


class UserLoginPayload(BaseModel):
    username: str = Field(..., min_length=3, max_length=40)
    password: str = Field(..., min_length=8, max_length=200)


class AuthUserResponse(BaseModel):
    id: str
    username: str
