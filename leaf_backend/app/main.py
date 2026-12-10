from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import base64
import hashlib
import json
import logging
import secrets
import threading
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Any

import httpx
from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from PIL import Image
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import Database
from app.rag.diseases import DISEASES
from app.rag.retrievers import LocalKnowledgeBase
from app.rag.service import RecommendationError, RecommendationService
from app.schemas import ChatRequest, RecommendationRequest, SigninRequest, SignupRequest
from app.security import (
    REFRESH_COOKIE,
    SlidingWindowLimiter,
    create_access_token,
    decode_access_token,
    get_client_ip,
    hash_password,
    make_refresh_token,
    rotate_refresh_token,
    store_refresh_token,
    verify_password,
)


logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("leafcare")


def create_app(
    settings: Settings | None = None,
    http_client: httpx.AsyncClient | None = None,
    database: Database | None = None,
    inference_engine: Any | None = None,
) -> FastAPI:
    configured = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.http_client = http_client or httpx.AsyncClient(
            follow_redirects=True,
            headers={"User-Agent": "LeafCareAI/1.0 (agricultural information service)"},
        )
        app.state.database = database or Database(configured)
        app.state.database.verify_schema()
        app.state.inference = inference_engine
        app.state.model_load_failed = False
        if app.state.inference is None:
            from app.ml.inference import LeafInferenceEngine

            try:
                app.state.inference = LeafInferenceEngine(
                    configured.models_dir, configured.crop_min_confidence
                )
            except Exception:
                app.state.inference = None
                app.state.model_load_failed = True
                logger.exception("model_load_failed")
        app.state.inference_semaphore = threading.BoundedSemaphore(
            max(1, configured.max_concurrent_inference)
        )
        app.state.limiter = SlidingWindowLimiter()
        app.state.recommendation_cache = {}
        app.state.recommendation_service = RecommendationService(
            app.state.http_client,
            configured,
            LocalKnowledgeBase(configured.kb_dir),
        )
        try:
            yield
        finally:
            await app.state.http_client.aclose()
            app.state.database.close()

    app = FastAPI(title="LeafCare AI API", version="1.0.0", lifespan=lifespan)
    app.state.settings = configured
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(configured.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
    )

    @app.middleware("http")
    async def request_security(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        path = request.url.path
        if configured.api_key and path.startswith("/api/") and path != "/api/health":
            supplied = request.headers.get("X-API-Key", "")
            if not secrets.compare_digest(supplied, configured.api_key):
                return _error_response(401, "Invalid API key", request_id)
        limiter = getattr(request.app.state, "limiter", None)
        if limiter:
            bucket, limit = _rate_bucket(path, configured)
            if bucket and not limiter.allow(
                get_client_ip(request, configured.trust_proxy), bucket, limit
            ):
                return _error_response(429, "Rate limit exceeded", request_id)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @app.exception_handler(HTTPException)
    async def http_error_handler(request: Request, exc: HTTPException):
        return _error_response(
            exc.status_code,
            str(exc.detail),
            getattr(request.state, "request_id", ""),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        return _error_response(
            422, "Request validation failed", getattr(request.state, "request_id", "")
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        logger.exception(
            "request_failed request_id=%s", getattr(request.state, "request_id", "")
        )
        return _error_response(
            500, "Internal server error", getattr(request.state, "request_id", "")
        )

    def get_session(request: Request):
        yield from request.app.state.database.session()

    def require_inference(request: Request):
        inference = getattr(request.app.state, "inference", None)
        if inference is None:
            raise HTTPException(
                503,
                "Leaf checks are temporarily unavailable. Account services remain available.",
            )
        return inference

    def current_user(
        authorization: str | None = Header(default=None),
        session: Session = Depends(get_session),
    ) -> dict[str, Any] | None:
        if not authorization:
            return None
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise HTTPException(401, "Invalid authorization header")
        try:
            user_id = decode_access_token(token, configured)
        except ValueError as exc:
            raise HTTPException(401, str(exc)) from exc
        user = session.execute(
            text(
                "SELECT id, email, full_name, preferred_language, is_active "
                "FROM users WHERE id=:user_id"
            ),
            {"user_id": user_id},
        ).mappings().first()
        if not user or not user["is_active"]:
            raise HTTPException(401, "Account is unavailable")
        return dict(user)

    def require_user(user: dict[str, Any] | None = Depends(current_user)):
        if user is None:
            raise HTTPException(401, "Sign in to access this resource")
        return user

    def issue_auth(session: Session, request: Request, user: dict[str, Any]):
        if not configured.jwt_secret:
            raise HTTPException(503, "JWT_SECRET is not configured")
        raw_token, token_hash, family_id = make_refresh_token()
        store_refresh_token(
            session,
            str(user["id"]),
            token_hash,
            family_id,
            datetime.now(timezone.utc) + timedelta(days=configured.refresh_token_days),
            request.headers.get("user-agent", ""),
            get_client_ip(request, configured.trust_proxy),
        )
        session.commit()
        return {
            "status": "ok",
            "access_token": create_access_token(str(user["id"]), configured),
            "token_type": "bearer",
            "expires_in": configured.access_token_minutes * 60,
            "user": _public_user(user),
        }, raw_token

    @app.get("/api/health")
    def health(request: Request):
        engine = getattr(request.app.state, "inference", None)
        return {
            "status": "ok" if engine else "degraded",
            "models_loaded": engine.loaded_models if engine else [],
            "rag_configured": bool(configured.openrouter_api_key),
        }

    @app.get("/api/meta")
    def meta(request: Request):
        return require_inference(request).meta()

    @app.post("/api/auth/signup")
    def signup(
        payload: SignupRequest,
        request: Request,
        session: Session = Depends(get_session),
    ):
        if not configured.jwt_secret:
            raise HTTPException(503, "JWT_SECRET is not configured")
        email = str(payload.email).strip().lower()
        exists = session.execute(
            text("SELECT 1 FROM users WHERE lower(email)=:email"), {"email": email}
        ).first()
        if exists:
            raise HTTPException(409, "An account with this email already exists")
        try:
            user = session.execute(
                text(
                    """INSERT INTO users (email, full_name, password_hash, preferred_language)
                       VALUES (:email, :full_name, :password_hash, 'en')
                       RETURNING id, email, full_name, preferred_language, is_active"""
                ),
                {
                    "email": email,
                    "full_name": payload.full_name.strip(),
                    "password_hash": hash_password(payload.password),
                },
            ).mappings().one()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(409, "An account with this email already exists") from exc
        response, refresh_token = issue_auth(session, request, dict(user))
        result = JSONResponse(response, status_code=201)
        _set_refresh_cookie(result, refresh_token, configured)
        return result

    @app.post("/api/auth/signin")
    def signin(
        payload: SigninRequest,
        request: Request,
        session: Session = Depends(get_session),
    ):
        email = str(payload.email).strip().lower()
        user = session.execute(
            text(
                """SELECT id, email, full_name, preferred_language, password_hash,
                          is_active, failed_login_count, locked_until
                   FROM users WHERE lower(email)=:email FOR UPDATE"""
            ),
            {"email": email},
        ).mappings().first()
        now = datetime.now(timezone.utc)
        if (
            not user
            or not user["is_active"]
            or (user["locked_until"] and user["locked_until"] > now)
            or not verify_password(payload.password, user["password_hash"])
        ):
            if user:
                failed = int(user["failed_login_count"] or 0) + 1
                locked = now + timedelta(minutes=15) if failed >= 5 else None
                session.execute(
                    text(
                        "UPDATE users SET failed_login_count=:failed, locked_until=:locked "
                        "WHERE id=:user_id"
                    ),
                    {"failed": failed, "locked": locked, "user_id": user["id"]},
                )
                session.commit()
            raise HTTPException(401, "Email or password is incorrect")
        session.execute(
            text(
                "UPDATE users SET failed_login_count=0, locked_until=NULL, last_login_at=now() "
                "WHERE id=:user_id"
            ),
            {"user_id": user["id"]},
        )
        response, refresh_token = issue_auth(session, request, dict(user))
        result = JSONResponse(response)
        _set_refresh_cookie(result, refresh_token, configured)
        return result

    @app.post("/api/auth/refresh")
    def refresh(request: Request, session: Session = Depends(get_session)):
        token = request.cookies.get(REFRESH_COOKIE)
        if not token:
            raise HTTPException(401, "Refresh token is missing")
        rotated = rotate_refresh_token(
            session,
            token,
            configured,
            request.headers.get("user-agent", ""),
            get_client_ip(request, configured.trust_proxy),
        )
        if not rotated:
            session.commit()
            raise HTTPException(401, "Refresh token is invalid or expired")
        user, new_refresh, expires_in = rotated
        if not configured.jwt_secret:
            raise HTTPException(503, "JWT_SECRET is not configured")
        session.commit()
        response = JSONResponse(
            {
                "status": "ok",
                "access_token": create_access_token(str(user["id"]), configured),
                "token_type": "bearer",
                "expires_in": expires_in,
                "user": _public_user(user),
            }
        )
        _set_refresh_cookie(response, new_refresh, configured)
        return response

    @app.post("/api/auth/signout")
    def signout(request: Request, session: Session = Depends(get_session)):
        token = request.cookies.get(REFRESH_COOKIE)
        if token:
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            session.execute(
                text("UPDATE refresh_tokens SET revoked_at=now() WHERE token_hash=:hash"),
                {"hash": token_hash},
            )
            session.commit()
        response = JSONResponse({"status": "ok"})
        response.delete_cookie(
            REFRESH_COOKIE, httponly=True, samesite="lax", path="/api/auth"
        )
        return response

    @app.get("/api/auth/me")
    def me(user: dict[str, Any] = Depends(require_user)):
        return {"status": "ok", "user": _public_user(user)}

    @app.post("/api/predict")
    def predict(
        request: Request,
        image: UploadFile = File(...),
        user: dict[str, Any] | None = Depends(current_user),
        session: Session = Depends(get_session),
    ):
        inference = require_inference(request)
        max_bytes = configured.max_upload_mb * 1024 * 1024
        raw = image.file.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise HTTPException(
                413, f"Image exceeds the {configured.max_upload_mb} MB upload limit"
            )
        try:
            with request.app.state.inference_semaphore:
                result = inference.predict(raw, request.state.request_id)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from exc
        if user:
            thumb = _thumbnail(raw)
            prediction_id = session.execute(
                text(
                    """INSERT INTO predictions
                       (user_id, status, crop, crop_confidence, disease_label,
                        disease_display, disease_confidence, is_healthy, crop_candidates,
                        top3_diseases, reliability, image_thumb, image_mime, image_sha256,
                        inference_ms)
                       VALUES (:user_id, :status, :crop, :crop_confidence, :disease_label,
                        :disease_display, :disease_confidence, :is_healthy,
                        CAST(:crop_candidates AS jsonb), CAST(:top3 AS jsonb),
                        CAST(:reliability AS jsonb), :image_thumb, :image_mime,
                        :image_sha256, :inference_ms) RETURNING id"""
                ),
                {
                    "user_id": str(user["id"]),
                    "status": result["status"],
                    "crop": (result.get("crop") or result.get("crop_prediction") or "").strip().lower(),
                    "crop_confidence": result.get("crop_confidence"),
                    "disease_label": result.get("disease"),
                    "disease_display": result.get("disease_display"),
                    "disease_confidence": result.get("disease_confidence"),
                    "is_healthy": result.get("is_healthy"),
                    "crop_candidates": json.dumps(result.get("crop_candidates", [])),
                    "top3": json.dumps(result.get("top3_diseases") or []),
                    "reliability": json.dumps(result.get("reliability") or {}),
                    "image_thumb": thumb,
                    "image_mime": image.content_type or "application/octet-stream",
                    "image_sha256": hashlib.sha256(raw).hexdigest(),
                    "inference_ms": int(result["inference_ms"]),
                },
            ).scalar_one()
            session.commit()
            result["id"] = str(prediction_id)
        return result

    @app.post("/api/recommend")
    async def recommend(
        payload: RecommendationRequest,
        request: Request,
        user: dict[str, Any] | None = Depends(current_user),
        session: Session = Depends(get_session),
    ):
        crop_key, disease = _resolve_disease(
            require_inference(request), payload.model_dump()
        )
        cache_key = (crop_key, disease, payload.language)
        now = time.monotonic()
        memory_cache = request.app.state.recommendation_cache
        cached_memory = memory_cache.get(cache_key)
        if cached_memory and cached_memory[0] > now and not payload.stream and cached_memory[1].get("summary"):
            result = dict(cached_memory[1])
            result["cached"] = True
            return result
        cached_db = session.execute(
            text(
                """SELECT content FROM recommendation_cache
                   WHERE crop=:crop AND disease_label=:disease AND language=:language
                     AND expires_at > now()"""
            ),
            {"crop": crop_key, "disease": disease, "language": payload.language},
        ).mappings().first()
        if cached_db and not payload.stream and dict(cached_db["content"]).get("summary"):
            result = dict(cached_db["content"])
            result["cached"] = True
            memory_cache[cache_key] = (now + configured.cache_ttl_s, result)
            return result

        event_stream = request.app.state.recommendation_service.events(
            crop_key, disease, payload.language
        )
        if payload.stream:
            async def cache_stream():
                async for event, data in event_stream:
                    if event == "result":
                        data["cached"] = False
                        if data.get("summary"):
                            memory_cache[cache_key] = (
                                time.monotonic() + configured.cache_ttl_s,
                                dict(data),
                            )
                    yield event, data

            return StreamingResponse(
                _sse(cache_stream()),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )
        try:
            result = await _collect_result(event_stream)
        except RecommendationError as exc:
            raise HTTPException(exc.status_code, exc.message) from exc
        result["cached"] = False
        if result.get("summary"):
            memory_cache[cache_key] = (time.monotonic() + configured.cache_ttl_s, dict(result))
            _cache_result(
                session,
                {"crop": crop_key, "disease": disease, "language": payload.language},
                result,
                configured.cache_ttl_s,
            )
        if user:
            _save_recommendation(
                session, str(user["id"]), payload.prediction_id, result
            )
        return result

    @app.post("/api/recommend/chat")
    async def recommend_chat(payload: ChatRequest, request: Request):
        crop_key, disease = _resolve_disease(
            require_inference(request),
            {"crop": payload.crop, "disease": payload.disease},
        )
        try:
            return await _collect_result(
                request.app.state.recommendation_service.events(
                    crop_key,
                    disease,
                    payload.language,
                    history=[item.model_dump() for item in payload.history],
                    question=payload.question,
                )
            )
        except RecommendationError as exc:
            raise HTTPException(exc.status_code, exc.message) from exc

    @app.get("/api/history")
    def history(
        user: dict[str, Any] = Depends(require_user),
        session: Session = Depends(get_session),
        limit: int = 50,
    ):
        limit = min(max(limit, 1), 100)
        rows = session.execute(
            text(
                """SELECT id, status, crop, crop_confidence, disease_label, disease_display,
                          disease_confidence, is_healthy, crop_candidates, top3_diseases,
                          reliability, image_thumb, image_mime, inference_ms, created_at
                   FROM predictions WHERE user_id=:user_id
                   ORDER BY created_at DESC LIMIT :limit"""
            ),
            {"user_id": str(user["id"]), "limit": limit},
        ).mappings().all()
        return {"items": [_history_item(row) for row in rows]}

    @app.delete("/api/history")
    def clear_history(
        user: dict[str, Any] = Depends(require_user),
        session: Session = Depends(get_session),
    ):
        session.execute(
            text("DELETE FROM predictions WHERE user_id=:user_id"),
            {"user_id": str(user["id"])},
        )
        session.commit()
        return {"status": "ok"}

    @app.delete("/api/history/{prediction_id}")
    def delete_history_item(
        prediction_id: str,
        user: dict[str, Any] = Depends(require_user),
        session: Session = Depends(get_session),
    ):
        deleted = session.execute(
            text("DELETE FROM predictions WHERE id=:prediction_id AND user_id=:user_id"),
            {"prediction_id": prediction_id, "user_id": str(user["id"])},
        ).rowcount
        session.commit()
        if not deleted:
            raise HTTPException(404, "Analysis was not found")
        return {"status": "ok"}

    return app


async def _sse(events):
    try:
        async for event, data in events:
            yield f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
    except RecommendationError as exc:
        yield f"event: error\ndata: {json.dumps({'status': 'error', 'error': exc.message})}\n\n"
    except Exception:
        yield f"event: error\ndata: {json.dumps({'status': 'error', 'error': 'Recommendation generation failed'})}\n\n"


async def _collect_result(events) -> dict[str, Any]:
    result = {}
    async for event, data in events:
        if event == "result":
            result = data
    if not result:
        raise HTTPException(502, "Recommendation generation failed")
    return result


def _resolve_disease(engine: Any, payload: dict[str, Any]) -> tuple[str, str]:
    crop_value = str(payload.get("crop", "")).strip().casefold()
    disease_value = str(payload.get("disease", "")).strip().casefold()
    crop_key = next(
        (
            key
            for key, metadata in engine.labels.items()
            if crop_value in {key.casefold(), metadata["crop_name"].casefold()}
        ),
        None,
    )
    if crop_key is None:
        raise HTTPException(422, "Unknown crop")
    for label in engine.labels[crop_key]["class_names"]:
        display = DISEASES[crop_key][label]["display"]
        if disease_value in {label.casefold(), str(display).casefold()}:
            return crop_key, label
    raise HTTPException(422, "Unknown disease for the selected crop")


def _cache_result(
    session: Session, key: dict[str, str], result: dict[str, Any], ttl: int
) -> None:
    session.execute(
        text(
            """INSERT INTO recommendation_cache
               (crop, disease_label, language, content, sources, grounded, llm_model, expires_at)
               VALUES (:crop, :disease, :language, CAST(:content AS jsonb),
                       CAST(:sources AS jsonb), :grounded, :model, :expires_at)
               ON CONFLICT (crop, disease_label, language) DO UPDATE SET
                 content=EXCLUDED.content, sources=EXCLUDED.sources,
                 grounded=EXCLUDED.grounded, llm_model=EXCLUDED.llm_model,
                 created_at=now(), expires_at=EXCLUDED.expires_at"""
        ),
        {
            **key,
            "content": json.dumps(result),
            "sources": json.dumps(result.get("sources", [])),
            "grounded": result.get("grounded", False),
            "model": result.get("model", ""),
            "expires_at": datetime.now(timezone.utc) + timedelta(seconds=ttl),
        },
    )
    session.commit()


def _save_recommendation(
    session: Session, user_id: str, prediction_id: str | None, result: dict[str, Any]
) -> None:
    if prediction_id:
        owns_prediction = session.execute(
            text("SELECT 1 FROM predictions WHERE id=:id AND user_id=:user_id"),
            {"id": prediction_id, "user_id": user_id},
        ).first()
        if not owns_prediction:
            prediction_id = None
    session.execute(
        text(
            """INSERT INTO recommendations
               (user_id, prediction_id, crop, disease_label, language, grounded,
                content, sources, llm_model)
               VALUES (:user_id, :prediction_id, :crop, :disease, :language, :grounded,
                       CAST(:content AS jsonb), CAST(:sources AS jsonb), :model)"""
        ),
        {
            "user_id": user_id,
            "prediction_id": prediction_id,
            "crop": result["crop"],
            "disease": result["disease"],
            "language": result["language"],
            "grounded": result["grounded"],
            "content": json.dumps(result),
            "sources": json.dumps(result.get("sources", [])),
            "model": result.get("model", ""),
        },
    )
    session.commit()


def _history_item(row: Any) -> dict[str, Any]:
    item = dict(row)
    thumb = item.pop("image_thumb", None)
    mime = item.pop("image_mime", None)
    item["id"] = str(item["id"])
    item["request_id"] = item["id"]
    item["disease"] = item.pop("disease_label", None)
    if isinstance(item.get("crop"), str) and item["crop"]:
        item["crop"] = item["crop"].capitalize()
    item["crop_prediction"] = item.get("crop") or "Unknown crop"
    item["created_at"] = item["created_at"].isoformat()
    if thumb:
        item["image_data_url"] = (
            f"data:{mime or 'image/jpeg'};base64,{base64.b64encode(thumb).decode()}"
        )
    return item


def _thumbnail(raw: bytes) -> bytes:
    with Image.open(BytesIO(raw)) as image:
        image.thumbnail((320, 320))
        if image.mode not in {"RGB", "L"}:
            image = image.convert("RGB")
        output = BytesIO()
        image.save(output, format="JPEG", quality=78, optimize=True)
        return output.getvalue()


def _public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(user["id"]),
        "email": user["email"],
        "full_name": user["full_name"],
        "preferred_language": user.get("preferred_language") or "en",
    }


def _set_refresh_cookie(response: JSONResponse, token: str, settings: Settings) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_days * 86400,
        path="/api/auth",
    )


def _rate_bucket(path: str, settings: Settings) -> tuple[str | None, int]:
    if path == "/api/predict":
        return "predict", settings.rate_limit_predict_per_min
    if path in {"/api/recommend", "/api/recommend/chat"}:
        return "recommend", settings.rate_limit_recommend_per_min
    return None, 0


def _error_response(status: int, message: str, request_id: str = "") -> JSONResponse:
    response = JSONResponse({"status": "error", "error": message}, status_code=status)
    if request_id:
        response.headers["X-Request-ID"] = request_id
    return response


app = create_app()