from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ChatCreate(BaseModel):
    title: str = Field(default="New chat", min_length=1, max_length=200)


class ChatRename(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class ChatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    sources: Optional[List[Any]] = None
    created_at: datetime


class LocationContext(BaseModel):
    """Optional place whose live weather / air quality is added to the answer."""
    name: str = Field(max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class MessageCreate(BaseModel):
    content: str = Field(min_length=2, max_length=2000)
    location: Optional[LocationContext] = None


class LocationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    country: str = Field(default="", max_length=120)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class LocationOut(LocationCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
