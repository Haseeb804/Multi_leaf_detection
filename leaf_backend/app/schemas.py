from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    error: str


class SignupRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class SigninRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AuthUser(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    preferred_language: str = "en"


class AuthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: AuthUser


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=1000)


class RecommendationRequest(BaseModel):
    crop: str = Field(min_length=1, max_length=40)
    disease: str = Field(min_length=1, max_length=120)
    language: Literal["en", "ur", "hi"] = "en"
    stream: bool = False
    prediction_id: str | None = None


class ChatRequest(BaseModel):
    crop: str = Field(min_length=1, max_length=40)
    disease: str = Field(min_length=1, max_length=120)
    question: str = Field(min_length=1, max_length=400)
    language: Literal["en", "ur", "hi"] = "en"
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=6)


class PredictionCandidate(BaseModel):
    crop: str
    probability: float


class DiseaseCandidate(BaseModel):
    disease: str
    probability: float


class PredictionResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    status: Literal["ok", "uncertain_crop"]
    request_id: str
    inference_ms: float
    crop_prediction: str
    crop_confidence: float
    crop_candidates: list[PredictionCandidate]
    crop: str | None = None
    disease: str | None = None
    disease_display: str | None = None
    is_healthy: bool | None = None
    disease_confidence: float | None = None
    top3_diseases: list[DiseaseCandidate] | None = None
    reliability: dict[str, Any] | None = None
    message: str | None = None


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    status: Literal["ok"] = "ok"
    grounded: bool
    crop: str
    disease: str
    disease_display: str
    language: Literal["en", "ur", "hi"]
    summary: str
    symptoms: list[str] = Field(default_factory=list)
    immediate_actions: list[str] = Field(default_factory=list)
    organic_options: list[str] = Field(default_factory=list)
    chemical_options: list[str] = Field(default_factory=list)
    prevention: list[str] = Field(default_factory=list)
    when_to_consult_expert: str = ""
    sources: list[dict[str, Any]] = Field(default_factory=list)
    model: str = ""
    generated_at: str = ""
    cached: bool = False
    disclaimer: str
