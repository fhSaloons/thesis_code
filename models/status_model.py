from typing import Optional

from pydantic import BaseModel


class StatusResponse(BaseModel):
    data: Optional[str]  # filename or None
    types: Optional[str] # filename or None
    model: Optional[str]  # model name or None
    releases: Optional[str]
    ticket: Optional[str]  # true or false
