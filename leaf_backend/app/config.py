from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(ROOT_DIR.parent / ".env", override=True)
    load_dotenv(ROOT_DIR / ".env", override=True)


@dataclass(frozen=True)
class Settings:
    models_dir: Path
    kb_dir: Path
    database_user: str
    database_password: str
    database_host: str
    database_port: int
    database_name: str
    cors_origins: tuple[str, ...]
    api_key: str | None
    jwt_secret: str
    access_token_minutes: int
    refresh_token_days: int
    cookie_secure: bool
    max_upload_mb: int
    crop_min_confidence: float
    max_concurrent_inference: int
    openrouter_api_key: str | None
    openrouter_model: str
    openrouter_base_url: str
    openrouter_referer: str | None
    openrouter_title: str
    llm_timeout_s: float
    retrieval_timeout_s: float
    rag_top_k: int
    cache_ttl_s: int
    contact_email: str | None
    enable_europepmc: bool
    enable_openalex: bool
    enable_wikipedia: bool
    allow_ungrounded_fallback: bool
    rate_limit_predict_per_min: int
    rate_limit_recommend_per_min: int
    trust_proxy: bool

    @property
    def database_url(self) -> str:
        configured_url = os.getenv("DATABASE_URL")
        if configured_url:
            return configured_url
        from sqlalchemy.engine import URL

        return URL.create(
            "postgresql+psycopg2",
            username=self.database_user,
            password=self.database_password,
            host=self.database_host,
            port=self.database_port,
            database=self.database_name,
        ).render_as_string(hide_password=False)


def get_settings() -> Settings:
    _load_dotenv()
    root = ROOT_DIR
    return Settings(
        models_dir=Path(os.getenv("MODELS_DIR", str(root / "models"))).resolve(),
        kb_dir=Path(os.getenv("KB_DIR", str(root / "knowledge_base"))).resolve(),
        database_user=os.getenv("DATABASE_USER", "postgres"),
        database_password=os.getenv("DATABASE_PASSWORD", ""),
        database_host=os.getenv("DATABASE_HOST", "localhost"),
        database_port=int(os.getenv("DATABASE_PORT", "5432")),
        database_name=os.getenv("DATABASE_NAME", "leaf_detection"),
        cors_origins=tuple(
            item.strip()
            for item in os.getenv(
                "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
            ).split(",")
            if item.strip()
        ),
        api_key=os.getenv("API_KEY") or None,
        jwt_secret=os.getenv("JWT_SECRET", ""),
        access_token_minutes=int(os.getenv("ACCESS_TOKEN_MINUTES", "20")),
        refresh_token_days=int(os.getenv("REFRESH_TOKEN_DAYS", "30")),
        cookie_secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "10")),
        crop_min_confidence=float(os.getenv("CROP_MIN_CONFIDENCE", "0.70")),
        max_concurrent_inference=int(os.getenv("MAX_CONCURRENT_INFERENCE", "2")),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY") or None,
        openrouter_model=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
        openrouter_base_url=os.getenv(
            "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
        ).rstrip("/"),
        openrouter_referer=os.getenv("OPENROUTER_REFERER") or None,
        openrouter_title=os.getenv("OPENROUTER_TITLE", "LeafCare AI"),
        llm_timeout_s=float(os.getenv("LLM_TIMEOUT_S", "60")),
        retrieval_timeout_s=float(os.getenv("RETRIEVAL_TIMEOUT_S", "12")),
        rag_top_k=int(os.getenv("RAG_TOP_K", "8")),
        cache_ttl_s=int(os.getenv("CACHE_TTL_S", "86400")),
        contact_email=os.getenv("CONTACT_EMAIL") or None,
        enable_europepmc=os.getenv("ENABLE_EUROPEPMC", "true").lower() == "true",
        enable_openalex=os.getenv("ENABLE_OPENALEX", "true").lower() == "true",
        enable_wikipedia=os.getenv("ENABLE_WIKIPEDIA", "true").lower() == "true",
        allow_ungrounded_fallback=(
            os.getenv("ALLOW_UNGROUNDED_FALLBACK", "false").lower() == "true"
        ),
        rate_limit_predict_per_min=int(os.getenv("RATE_LIMIT_PREDICT_PER_MIN", "30")),
        rate_limit_recommend_per_min=int(
            os.getenv("RATE_LIMIT_RECOMMEND_PER_MIN", "10")
        ),
        trust_proxy=os.getenv("TRUST_PROXY", "false").lower() == "true",
    )