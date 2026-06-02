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
