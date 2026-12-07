from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum as PyEnum
from sqlalchemy import (
    Float, String, Integer, DateTime, ForeignKey, Enum as SAEnum, Index, func,
    LargeBinary, JSON, Boolean, Text
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, deferred
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import CheckConstraint

from pydantic import BaseModel, ConfigDict

class Base(DeclarativeBase):
    pass

class Student(Base):
    __tablename__ = "students"

    email: Mapped[str] = mapped_column(String(320), primary_key=True)
    name: Mapped[str] = mapped_column(String(256))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

    course: Mapped[str] = mapped_column(String(320))
    section: Mapped[str] = mapped_column(String(320))
    term: Mapped[str] = mapped_column(String(320))
    condition: Mapped[str | None] = mapped_column(String(128), nullable=True)
    viewed_informed_consent: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    papers: Mapped[List[Paper]] = relationship(
        back_populates="owner", cascade="all, delete-orphan", lazy="noload"
    )
    review_assignments: Mapped[List[ReviewAssignment]] = relationship(
        back_populates="reviewer", cascade="all, delete-orphan", lazy="noload"
    )
    sessions: Mapped[List[ThinkAloudSession]] = relationship(
        back_populates="student", cascade="all, delete-orphan", lazy="noload"
    )
    logs: Mapped[List["Log"]] = relationship(
        back_populates="student", cascade="all,delete-orphan", lazy="noload"
    )
    think_aloud_comments: Mapped[List[ThinkAloudComment]] = relationship(
        back_populates="student", cascade="all,delete-orphan", lazy="noload"
    )

class StudentIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    email: str
    name: str
    created_at: Optional[datetime] = None
    course: str
    section: str
    term: str
    condition: str | None = None

class StudentOut(StudentIn):
    model_config = ConfigDict(from_attributes=True)
    email: str
    created_at: datetime

class ThinkAloudCommentAudio(Base):
    __tablename__ = "think_aloud_comment_audio"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    think_aloud_comment_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("think_aloud_comments.id", ondelete="CASCADE")
    )
    blob: Mapped[bytes] = deferred(mapped_column(LargeBinary, nullable=False))
    think_aloud_comment: Mapped[ThinkAloudComment] = relationship(
        back_populates="audio",
    )

class ThinkAloudComment(Base):
    __tablename__ = "think_aloud_comments"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE")
    )
    student_email: Mapped[str] = mapped_column(
        String, ForeignKey("students.email", ondelete="CASCADE")
    )
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    accepted: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    starttime: Mapped[float] = mapped_column(Float)
    endtime: Mapped[float] = mapped_column(Float)
    transcription: Mapped[str] = mapped_column(Text)
    overall_quality: Mapped[str | None] = mapped_column(Text, nullable=True)
    subjectiveness: Mapped[str] = mapped_column(Text)
    localness: Mapped[str] = mapped_column(Text)
    temporality: Mapped[str] = mapped_column(Text)
    overall_sentiment: Mapped[int | None] = mapped_column(Integer, nullable=True)

    student: Mapped[Student] = relationship(
        back_populates="think_aloud_comments"
    )
    audio: Mapped[ThinkAloudCommentAudio] = relationship(
        back_populates="think_aloud_comment", lazy="noload"
    )

class ThinkAloudCommentIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    paper_id: uuid.UUID
    student_email: str
    created: Optional[datetime] = None
    accepted: bool | None = None
    starttime: float
    endtime: float
    transcription: str
    overall_quality: str | None = None
    subjectiveness: str
    localness: str
    temporality: str
    overall_sentiment: int | None = None

class ThinkAloudCommentOut(ThinkAloudCommentIn):
    id: uuid.UUID

class Paper(Base):
    __tablename__ = "papers"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_student_email: Mapped[str] = mapped_column(
        String, ForeignKey("students.email", ondelete="CASCADE"), index=True
    )
    assignment_name: Mapped[str] = mapped_column(String(255), nullable=False)
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(64), default="application/pdf")
    blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)

    owner: Mapped[Student] = relationship(back_populates="papers")
    review_assignments: Mapped[List[ReviewAssignment]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", lazy="noload"
    )
    sessions: Mapped[List[ThinkAloudSession]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", lazy="noload"
    )

class PaperIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    owner_student_email: str
    filename: str
    content_type: str

class PaperOut(PaperIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    owner_student_email: str
    filename: str
    content_type: str

class ReviewStatusEnum(str, PyEnum):
    ASSIGNED = "ASSIGNED"
    STARTED = "STARTED"
    SUBMITTED = "SUBMITTED"

class ReviewAssignment(Base):
    __tablename__ = "review_assignments"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    reviewer_student_email: Mapped[str] = mapped_column(
        String, ForeignKey("students.email", ondelete="CASCADE"), index=True
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[ReviewStatusEnum] = mapped_column(
        SAEnum(ReviewStatusEnum, name="review_status_enum"),
        default=ReviewStatusEnum.ASSIGNED,
        nullable=False,
        index=True
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    reviewer: Mapped[Student] = relationship(back_populates="review_assignments")
    paper: Mapped[Paper] = relationship(back_populates="review_assignments", lazy="noload")

    __table_args__ = (
        Index("uq_review_unique", "reviewer_student_email", "paper_id", unique=True),
    )

class ReviewAssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    reviewer_student_email: str
    paper_id: uuid.UUID
    status: str
    submitted_at: Optional[datetime]

class ThinkAloudSession(Base):
    __tablename__ = "thinkaloud_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    student_email: Mapped[str] = mapped_column(
        String, ForeignKey("students.email", ondelete="CASCADE"), index=True
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    audio_uri: Mapped[str | None] = mapped_column(String)
    transcription_response: Mapped[dict[str,Any] | None] = mapped_column(JSON)

    student: Mapped[Student] = relationship(back_populates="sessions", lazy="noload")
    paper: Mapped[Paper] = relationship(back_populates="sessions", lazy="noload")
    scroll_events: Mapped[List[ScrollEvent]] = relationship(
        back_populates="session", cascade="all, delete-orphan", lazy="noload"
    )
    audio_chunks: Mapped[List[AudioChunk]] = relationship(
        back_populates="session", cascade="all, delete-orphan", lazy="noload"
    )
    # transcription_results: Mapped[List[GoogleBatchTranscriptionOperationResult]] = relationship(
    #     back_populates="thinkaloud_session",
    #     cascade="all, delete-orphan"
    # )

    __table_args__ = (
        Index("idx_session_student_paper_time", "student_email", "paper_id", "created_at"),
    )

class ThinkAloudSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    student_email: str
    paper_id: uuid.UUID
    created_at: datetime

# class GoogleBatchTranscriptionOperation(Base):
#     __tablename__ = "google_batch_transcription_operations"

#     name: Mapped[str] = mapped_column(
#         String,
#         primary_key=True,
#     )
#     done: Mapped[bool | None] = mapped_column(Boolean)
#     metadata_: Mapped[GoogleBatchTranscriptionOperationMetadata] = relationship(
#         back_populates="operation",
#         uselist=False,
#         cascade="all, delete-orphan"
#     )
#     response: Mapped[GoogleBatchTranscriptionOperationResponse] = relationship(
#         back_populates="operation",
#         uselist=False,
#         cascade="all, delete-orphan"
#     )

# class GoogleBatchTranscriptionOperationMetadata(Base):
#     __tablename__ = "google_batch_transcription_operation_metadata"

#     id: Mapped[str] = mapped_column(
#         String,
#         ForeignKey("google_batch_transcription_operations.name"),
#         primary_key=True,
#     )
#     type: Mapped[str] = mapped_column(String)
#     createTime: Mapped[datetime] = mapped_column(DateTime)
#     updateTime: Mapped[datetime] = mapped_column(DateTime)
#     resource: Mapped[str] = mapped_column(String)
#     method: Mapped[str] = mapped_column(String)
#     batchRecognizeRequest: Mapped[dict[str, Any]] = mapped_column(JSON)
#     progressPercent: Mapped[int] = mapped_column(Integer)

#     operation: Mapped[GoogleBatchTranscriptionOperation] = relationship(
#         back_populates="metadata_",
#     )

# class GoogleBatchTranscriptionOperationResponse(Base):
#     __tablename__ = "google_batch_transcription_operation_responses"

#     id: Mapped[str] = mapped_column(
#         String,
#         ForeignKey("google_batch_transcription_operations.name"),
#         primary_key=True,
#     )

#     type: Mapped[str] = mapped_column(String)
#     totalBilledDuration: Mapped[str | None] = mapped_column(String)

#     results: Mapped[List[GoogleBatchTranscriptionOperationResult]] = relationship(
#         back_populates="response",
#     )

#     operation: Mapped[GoogleBatchTranscriptionOperation] = relationship(
#         back_populates="response",
#     )

# class GoogleBatchTranscriptionOperationResult(Base):
#     __tablename__ = "google_batch_transcription_operation_results"

#     id: Mapped[int] = mapped_column(
#         primary_key=True,
#     )
#     response_id: Mapped[str] = mapped_column(
#         String,
#         ForeignKey("google_batch_transcription_operation_responses.id")
#     )

#     key: Mapped[str] = mapped_column(
#         String,
#         ForeignKey("thinkaloud_sessions.audio_uri")
#     )
#     thinkaloud_session: Mapped[ThinkAloudSession] = relationship(
#         back_populates="transcription_results",
#     )
#     value: Mapped[OperationResultValue] = relationship(
#         back_populates="result",
#         uselist=False,
#         cascade="all, delete-orphan",
#     )
#     response: Mapped[GoogleBatchTranscriptionOperationResponse] = relationship(
#         back_populates="results",
#     )

# class OperationResultValue(Base):
#     __tablename__ = "google_batch_transcription_operation_values"

#     id: Mapped[int] = mapped_column(
#         ForeignKey("google_batch_transcription_operation_results.id"),
#         primary_key=True,
#     )

#     uri: Mapped[str] = mapped_column(String)
#     metadata_: Mapped[dict[str,Any] | None] = mapped_column(JSON)
#     error: Mapped[OperationError] = relationship(
#         back_populates="value",
#         uselist=False,
#         cascade="all, delete-orphan",
#     )
#     cloudStorageResult: Mapped[CloudStorageResult] = relationship(
#         back_populates="value",
#         uselist=False,
#         cascade="all, delete-orphan",
#     )
#     result: Mapped[GoogleBatchTranscriptionOperationResult] = relationship(
#         back_populates="value"
#     )

# class OperationError(Base):
#     __tablename__ = "google_batch_transcription_operation_errors"

#     id: Mapped[int] = mapped_column(
#         ForeignKey("google_batch_transcription_operation_values.id"),
#         primary_key=True,
#     )

#     code: Mapped[int] = mapped_column(Integer)
#     message: Mapped[str] = mapped_column(String)

#     value: Mapped[OperationResultValue] = relationship(
#         back_populates="error",
#     )

# class CloudStorageResult(Base):
#     __tablename__ = "google_batch_transcription_operation_storage_results"

#     id: Mapped[int] = mapped_column(
#         ForeignKey("google_batch_transcription_operation_values.id"),
#         primary_key=True,
#     )

#     uri: Mapped[str] = mapped_column(String)

#     value: Mapped[OperationResultValue] = relationship(
#         back_populates="cloudStorageResult",
#     )

# class GoogleBatchTranscriptionOperationSchema(BaseModel):
#     name: str
#     metadata_: GoogleBatchTranscriptionOperationMetadataSchema = Field(alias="metadata")
#     done: bool | None = None
#     response: GoogleBatchTranscriptionOperationResponseSchema | None = None

# class GoogleBatchTranscriptionOperationMetadataSchema(BaseModel):
#     model_config = {
#         "populate_by_name": True
#     }

#     type: str = Field(alias='@type')
#     createTime: datetime
#     updateTime: datetime
#     resource: str
#     method: str
#     batchRecognizeRequest: dict[str, Any]
#     progressPercent: int | None = None


# class GoogleBatchTranscriptionOperationResponseSchema(BaseModel):
#     model_config = {
#         "populate_by_name": True
#     }

#     type: str = Field(alias='@type')
#     results: List[GoogleBatchTranscriptionOperationResultSchema] | None = None
#     totalBilledDuration: str | None = None

#     @field_validator("results", mode="before")
#     @classmethod
#     def convert_dict_to_items(cls, v):
#         if isinstance(v, list):
#             return v
#         if isinstance(v, dict):
#             return [{"key": k, "value": v[k]} for k in v]
#         raise TypeError(f"Expected dict or list: got {type(v)}")

# class GoogleBatchTranscriptionOperationResultSchema(BaseModel):
#     key: AnyUrl
#     value: OperationResultValueSchema

# class OperationResultValueSchema(BaseModel):
#     uri: AnyUrl
#     metadata_: dict[str, Any] | None = Field(None, alias="metadata")
#     error: OperationErrorSchema | None = None
#     cloudStorageResult: CloudStorageResultSchema

# class OperationErrorSchema(BaseModel):
#     code: int
#     message: str

# class CloudStorageResultSchema(BaseModel):
#     uri: AnyUrl

# ### transcript

# class GoogleBatchTranscriptionResponseSchema(BaseModel):
#     results: List[TranscriptionResultSchema]

# class TranscriptionResultSchema(BaseModel):
#     alternatives: List[TranscriptionAlternativeSchema]

# class TranscriptionAlternativeSchema(BaseModel):
#     transcript: str
#     words: List[TranscriptWordSchema]

# class TranscriptWordSchema(BaseModel):
#     startOffset: str | None = None
#     endOffset: str | None = None
#     word: str

###

class ScrollEvent(Base):
    __tablename__ = "scroll_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    session_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("thinkaloud_sessions.id", ondelete="CASCADE"),
        index=True
    )

    t_ms: Mapped[int] = mapped_column(Integer, index=True)     # envelope.t
    ch: Mapped[str] = mapped_column(String(64), index=True)     # envelope.ch
    kind: Mapped[str] = mapped_column(String(64), index=True)   # envelope.kind
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)  # envelope.payload

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    session: Mapped[ThinkAloudSession] = relationship(back_populates="scroll_events")

    __table_args__ = (
        Index("idx_scroll_session_time", "session_id", "t_ms"),
        Index("idx_scroll_session_kind", "session_id", "ch", "kind"),
        Index("idx_scroll_payload_gin", "payload", postgresql_using="gin"),
    )

class ScrollEventIn(BaseModel):
    t_ms: int
    ch: str
    kind: str
    payload: Dict[str, Any]


class ScrollEventOut(ScrollEventIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    session_id: uuid.UUID
    created_at: datetime

class AudioChunk(Base):
    __tablename__ = "audio_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    session_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("thinkaloud_sessions.id", ondelete="CASCADE"),
        index=True
    )

    t_ms: Mapped[int] = mapped_column(Integer, index=True)            # envelope.t
    ends_at_ms: Mapped[Optional[int]] = mapped_column(Integer, index=True)  # envelope.endsAt
    ch: Mapped[str] = mapped_column(String(64), index=True)           # envelope.ch (e.g., "audio")
    kind: Mapped[str] = mapped_column(String(64), index=True)         # envelope.kind (e.g., "chunk")

    # Payload fields
    sr: Mapped[int] = mapped_column(Integer)                          # payload.sr
    blob: Mapped[bytes] = deferred(mapped_column(LargeBinary, nullable=False))  # payload.data (PCM16 mono)
    num_samples: Mapped[int] = mapped_column(Integer)                 # derived: len(blob)/2
    duration_ms: Mapped[int] = mapped_column(Integer)                 # derived: (num_samples / sr) * 1000

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    session: Mapped[ThinkAloudSession] = relationship(back_populates="audio_chunks")

    __table_args__ = (
        Index("idx_audio_session_time", "session_id", "t_ms"),
        Index("uq_audio_session_t", "session_id", "t_ms", unique=True),
        CheckConstraint("num_samples >= 0", name="chk_audio_num_samples_nonneg"),
        CheckConstraint("sr >= 8000 AND sr <= 96000", name="chk_audio_sr_range"),
    )

class AudioChunkMetaIn(BaseModel):
    t_ms: int
    ends_at_ms: Optional[int] = None
    ch: str
    kind: str
    sr: int


class AudioChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    session_id: uuid.UUID
    t_ms: int
    ends_at_ms: Optional[int]
    ch: str
    kind: str
    sr: int
    num_samples: int
    duration_ms: int
    created_at: datetime

class LogLevelEnum(str, PyEnum):
    VIEW  = "VIEW"
    INFO  = "INFO"
    WARN  = "WARN"
    ERROR = "ERROR"

class Log(Base):
    __tablename__ = "logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False,
    )

    level: Mapped[LogLevelEnum] = mapped_column(
        SAEnum(LogLevelEnum, name="log_level_enum"),
        nullable=False,
    )
    message: Mapped[str] = mapped_column(String, nullable=False)
    data: Mapped[str] = mapped_column(String, nullable=True)

    student_email: Mapped[str] = mapped_column(
        String, ForeignKey("students.email", ondelete="CASCADE"), nullable=True
    )
    student: Mapped["Student"] = relationship(back_populates="logs", lazy="noload")

class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    timestamp: datetime
    level: str
    message: str

class MoodleDeployment(Base):
    __tablename__ = "moodle_deployments"

    iss: Mapped[str] = mapped_column(
        String,
        primary_key=True,
    )
    client_id: Mapped[str] = mapped_column(
        String,
        primary_key=True,
    )
    auth_login_url: Mapped[str] = mapped_column(
        String,
    )
    key_set_url: Mapped[str] = mapped_column(
        String,
    )
    pid: Mapped[str] = mapped_column(
        String
    )

for _M in (
    StudentOut, PaperOut, ReviewAssignmentOut, ThinkAloudSessionOut,
    ScrollEventIn, ScrollEventOut, AudioChunkMetaIn, AudioChunkOut,
):
    _M.model_rebuild()
