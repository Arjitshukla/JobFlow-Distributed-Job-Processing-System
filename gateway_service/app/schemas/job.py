from typing import Literal
from pydantic import BaseModel, Field


class JobCreateRequest(BaseModel):
    """Validate incoming job creation requests."""

    name: str = Field(
        min_length=3,
        max_length=100,
        description="Name of the job"
    )

    job_type: str = Field(
        min_length=3,
        max_length=50,
        description="Type of job to execute"
    )

    priority: Literal["low", "medium", "high"] = Field(
        default="medium",
        description="Job execution priority"
    )



class JobResponse(BaseModel):
    """Define the public job response returned to clients."""

    id: int
    name: str
    job_type: str
    priority: str
    status: str
