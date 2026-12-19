from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content_html: str = ""


class DocumentRename(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class DocumentContentUpdate(BaseModel):
    content_html: str


class ShareCreate(BaseModel):
    email: str = Field(min_length=3, max_length=255)


class DocumentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    owner_id: int
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def assume_utc(cls, value: datetime) -> datetime:
        # SQLite drops tzinfo; we always store UTC, so say so in the JSON ("...Z").
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class DocumentOut(DocumentSummary):
    content_html: str
    shared_with: list[UserOut] = []


class DocumentLists(BaseModel):
    owned: list[DocumentSummary]
    shared: list[DocumentSummary]
