"""LightLingo API. Never fabricates translations: no provider means status 'unavailable'."""
from __future__ import annotations

import base64
import logging
import os
import threading
import time
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from lightlingo.capabilities import CapabilityRegistry, Stage, capability_matrix, load_capabilities
from lightlingo.feedback import FeedbackIn, FeedbackStore, PostgresFeedbackStore
from lightlingo.review import DecisionIn, PostgresReviewStore, Reviewer, ReviewDecision, build_dataset, record_state
from lightlingo.languages import LanguageRegistry, load_registry
from lightlingo.providers.base import (
    ASRProvider,
    ProviderError,
    ProviderUnavailable,
    TranslationProvider,
    TTSProvider,
)
from lightlingo.quota import CircuitBreaker, CircuitOpen, QuotaExceeded, QuotaGuard
from lightlingo.schemas import HealthResponse, TranslateRequest, TranslateResponse, TranslateStatus


log = logging.getLogger("lightlingo")


def _ms(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


# Upload and rate limits for public endpoints. Override with LIGHTLINGO_MAX_AUDIO_BYTES and LIGHTLINGO_RATE_PER_MINUTE.
DEFAULT_MAX_AUDIO_BYTES = 10 * 1024 * 1024
DEFAULT_RATE_PER_MINUTE = 60


class TooLarge(Exception):
    pass


class RateLimiter:
    """Fixed one-minute window per client key. In memory: resets on restart and is per process."""

    def __init__(self, per_minute: int) -> None:
        self._limit = per_minute
        self._windows: dict[str, tuple[int, int]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        minute = int((now if now is not None else time.time()) // 60)
        with self._lock:
            window, count = self._windows.get(key, (minute, 0))
            if window != minute:
                window, count = minute, 0
            if count >= self._limit:
                self._windows[key] = (window, count)
                return False
            self._windows[key] = (window, count + 1)
            return True


def client_key(request: Request, proxy_hops: int) -> str:
    """Rate-limit key. With proxy_hops=0 it is the socket peer. With N>0 it is the Nth entry from the RIGHT of
    X-Forwarded-For, which is what our own trusted proxies appended; entries further left are client-supplied and ignored."""
    if proxy_hops > 0:
        parts = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
        if len(parts) >= proxy_hops:
            return parts[-proxy_hops]
    return request.client.host if request.client else "unknown"


def create_app(
    registry: LanguageRegistry | None = None,
    provider: TranslationProvider | None = None,
    asr: ASRProvider | None = None,
    tts: TTSProvider | None = None,
    capabilities: CapabilityRegistry | None = None,
    quota: QuotaGuard | None = None,
    feedback_path: str | os.PathLike | None = None,
) -> FastAPI:
    app = FastAPI(title="LightLingo", version="0.0.1")
    app.state.registry = registry or load_registry()
    app.state.provider = provider
    app.state.asr = asr
    app.state.tts = tts
    app.state.capabilities = capabilities if capabilities is not None else load_capabilities()
    app.state.capabilities.validate_against(app.state.registry)
    # Set LIGHTLINGO_QUOTA_FILE to persist counters across restarts; unset means in-memory only.
    app.state.quota = quota or QuotaGuard(path=os.environ.get("LIGHTLINGO_QUOTA_FILE") or None)
    app.state.breaker = CircuitBreaker()
    app.state.max_audio_bytes = int(os.environ.get("LIGHTLINGO_MAX_AUDIO_BYTES") or DEFAULT_MAX_AUDIO_BYTES)
    proxy_hops = int(os.environ.get("LIGHTLINGO_PROXY_HOPS") or 0)
    limiter = RateLimiter(int(os.environ.get("LIGHTLINGO_RATE_PER_MINUTE") or DEFAULT_RATE_PER_MINUTE))

    @app.middleware("http")
    async def _rate_limit(request: Request, call_next):
        if request.url.path.startswith("/v1/") and not limiter.allow(client_key(request, proxy_hops)):
            return _error(429, "rate_limited", "Too many requests. Wait a minute and try again.")
        return await call_next(request)

    async def read_audio(upload: UploadFile, request: Request) -> bytes:
        limit = app.state.max_audio_bytes
        # Header pre-check stops huge bodies early; it allows 64 KiB for multipart overhead.
        # The exact file limit is enforced on the bytes read below.
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > limit + 64 * 1024:
            raise TooLarge()
        data = await upload.read(limit + 1)
        if len(data) > limit:
            raise TooLarge()
        return data
    # Feedback goes to Postgres when DATABASE_URL is set, else to LIGHTLINGO_FEEDBACK_FILE; with neither, the endpoint refuses rather than drop it.
    database_url = os.environ.get("DATABASE_URL")
    feedback_path = feedback_path or os.environ.get("LIGHTLINGO_FEEDBACK_FILE")
    review_store: PostgresReviewStore | None = None
    if database_url:
        # A database that is down or misconfigured must not take the whole app offline: feedback and review
        # report "disabled" and everything else keeps serving.
        try:
            app.state.feedback = PostgresFeedbackStore(database_url)
            review_store = PostgresReviewStore(database_url)
        except Exception as e:
            log.error("Database unavailable at startup; feedback and review disabled (%s)", type(e).__name__)
            app.state.feedback = None
            review_store = None
    else:
        app.state.feedback = FeedbackStore(feedback_path) if feedback_path else None

    @app.exception_handler(RequestValidationError)
    async def _on_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Report which fields failed, never echo the submitted text.
        fields = ", ".join(".".join(str(p) for p in e["loc"][1:]) or "body" for e in exc.errors())
        return _error(422, "invalid_request", f"Invalid request fields: {fields}")

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(status="ok", provider_configured=app.state.provider is not None)

    @app.get("/v1/languages", response_model=LanguageRegistry)
    def languages() -> LanguageRegistry:
        return app.state.registry

    @app.get("/v1/capability-matrix")
    def get_capability_matrix() -> list[dict]:
        return capability_matrix(app.state.registry, app.state.capabilities)

    def _unavailable(req: TranslateRequest, message: str) -> JSONResponse:
        body = TranslateResponse(
            status=TranslateStatus.unavailable,
            source_lang=req.source_lang,
            target_lang=req.target_lang,
            message=message,
        )
        return JSONResponse(status_code=503, content=body.model_dump(mode="json"))

    @app.post("/v1/translate")
    def translate(req: TranslateRequest):
        reg: LanguageRegistry = app.state.registry
        for lang in (req.source_lang, req.target_lang):
            if reg.get(lang) is None:
                return _error(400, "unknown_language", f"Unknown language id: {lang}")
        if req.source_lang == req.target_lang:
            return _error(400, "identical_languages", "source_lang and target_lang must differ")
        if not reg.has_pair(req.source_lang, req.target_lang):
            return _error(400, "unsupported_pair", "This language pair is not configured")

        provider: TranslationProvider | None = app.state.provider
        if provider is None:
            return _unavailable(req, "No translation provider is configured.")
        try:
            output = provider.translate(req.text, req.source_lang, req.target_lang)
        except ProviderUnavailable:
            return _unavailable(req, "The translation provider is currently unavailable.")
        except ProviderError:
            return _error(502, "provider_error", "The translation provider failed.")
        if not output or not output.strip():
            return _error(502, "provider_error", "The translation provider returned no output.")
        return TranslateResponse(
            status=TranslateStatus.ok,
            source_lang=req.source_lang,
            target_lang=req.target_lang,
            translation=output,
            provider=provider.name,
            model_version=provider.version,
        )

    def _run_stage(stage: str, language: str, call) -> dict:
        """Run one provider call under the capability registry and quota guard. Never fabricates output."""
        cap = app.state.capabilities.get(language, Stage(stage))
        if cap is None:
            return {"status": "unavailable", "message": f"No {stage} provider for {language}."}
        breaker: CircuitBreaker = app.state.breaker
        try:
            breaker.check(cap.provider)
        except CircuitOpen:
            return {"status": "unavailable", "provider": cap.provider, "message": "Provider is paused after repeated failures."}
        try:
            app.state.quota.consume(cap.provider)
        except QuotaExceeded:
            return {"status": "unavailable", "provider": cap.provider, "message": "Provider quota reached."}
        started = time.perf_counter()
        try:
            out = call()
        except ProviderUnavailable:
            breaker.record_failure(cap.provider)
            return {"status": "unavailable", "provider": cap.provider, "message": "Provider is unavailable.", "latency_ms": _ms(started)}
        except ProviderError:
            breaker.record_failure(cap.provider)
            return {"status": "error", "provider": cap.provider, "message": "Provider failed.", "latency_ms": _ms(started)}
        if not out:
            breaker.record_failure(cap.provider)
            return {"status": "error", "provider": cap.provider, "message": "Provider returned no output.", "latency_ms": _ms(started)}
        breaker.record_success(cap.provider)
        return {"status": "ok", "provider": cap.provider, "model_version": cap.model_version, "latency_ms": _ms(started), "output": out}

    @app.post("/v1/feedback", status_code=201)
    def feedback(item: FeedbackIn):
        reg: LanguageRegistry = app.state.registry
        for lang in (item.source_lang, item.target_lang):
            if reg.get(lang) is None:
                return _error(400, "unknown_language", f"Unknown language id: {lang}")
        store: FeedbackStore | None = app.state.feedback
        if store is None:
            return _error(503, "feedback_disabled", "Feedback storage is not configured.")
        return store.add(item).model_dump()

    # Reviewer endpoints (REMEMBER.md part 13, A4). Need DATABASE_URL and a reviewer token (scripts/reviewers.py); otherwise they refuse.
    def _reviewer(request: Request, senior_only: bool = False) -> Reviewer | JSONResponse:
        if review_store is None or app.state.feedback is None:
            return _error(503, "review_disabled", "Review storage is not configured.")
        token = request.headers.get("x-reviewer-token") or ""
        reviewer = review_store.reviewer_for_token(token) if token else None
        if reviewer is None:
            return _error(401, "unauthorized", "Reviewer token missing, wrong, or revoked.")
        if senior_only and not reviewer.senior:
            return _error(403, "senior_required", "Only a senior reviewer can export a dataset.")
        return reviewer

    @app.post("/v1/review/decisions", status_code=201)
    def review_decision(request: Request, body: DecisionIn):
        who = _reviewer(request)
        if isinstance(who, JSONResponse):
            return who
        decision = ReviewDecision(
            record_id=body.record_id,
            reviewer_id=who.reviewer_id,
            verdict=body.verdict,
            senior=who.senior and body.verdict == "approve",
            notes=body.notes,
        )
        review_store.add(decision)
        return {"record_id": decision.record_id, "reviewer_id": who.reviewer_id, "recorded": True}

    @app.get("/v1/review/queue")
    def review_queue(request: Request):
        who = _reviewer(request)
        if isinstance(who, JSONResponse):
            return who
        decisions = review_store.all()
        items = []
        for r in app.state.feedback.all():
            # Only records the user allowed for review ever reach a reviewer.
            if not r.consent.use_for_review:
                continue
            mine = [d for d in decisions if d.record_id == r.id]
            items.append(
                {
                    "id": r.id,
                    "source_lang": r.source_lang,
                    "target_lang": r.target_lang,
                    "feedback_type": r.feedback_type,
                    "correction": r.correction,
                    "note": r.note,
                    "state": record_state(mine),
                    "decisions": len(mine),
                }
            )
        return {"items": items}

    @app.post("/v1/review/export")
    def review_export(request: Request, version: int = Form(ge=1)):
        who = _reviewer(request, senior_only=True)
        if isinstance(who, JSONResponse):
            return who
        ids, content = build_dataset(app.state.feedback.all(), review_store.all())
        try:
            review_store.save_dataset(version, ids, content)
        except FileExistsError as e:
            return _error(409, "version_exists", str(e))
        return {"version": version, "record_ids": ids}

    @app.get("/v1/review/datasets/{version}")
    def review_dataset(request: Request, version: int):
        who = _reviewer(request, senior_only=True)
        if isinstance(who, JSONResponse):
            return who
        content = review_store.get_dataset(version)
        if content is None:
            return _error(404, "not_found", "No such dataset version.")
        return PlainTextResponse(content, media_type="application/x-ndjson")

    @app.post("/v1/asr")
    async def asr_only(
        request: Request,
        source_lang: str = Form(min_length=1, max_length=16),
        audio: UploadFile = File(...),
    ):
        if app.state.registry.get(source_lang) is None:
            return _error(400, "unknown_language", f"Unknown language id: {source_lang}")
        if app.state.asr is None:
            return {"status": "unavailable", "message": "No ASR provider configured.", "transcript": None}
        try:
            audio_bytes = await read_audio(audio, request)
        except TooLarge:
            return _error(413, "audio_too_large", f"Audio must be at most {app.state.max_audio_bytes} bytes.")
        stage = _run_stage("asr", source_lang, lambda: app.state.asr.transcribe(audio_bytes, source_lang))
        return {
            "source_lang": source_lang,
            "transcript": stage.pop("output", None),
            **stage,
        }

    @app.post("/v1/tts")
    def tts_only(
        text: str = Form(min_length=1, max_length=2000),
        target_lang: str = Form(min_length=1, max_length=16),
    ):
        if app.state.registry.get(target_lang) is None:
            return _error(400, "unknown_language", f"Unknown language id: {target_lang}")
        if app.state.tts is None:
            return {"status": "unavailable", "message": "No TTS provider configured.", "speech_base64": None}
        stage = _run_stage("tts", target_lang, lambda: app.state.tts.synthesize(text, target_lang))
        speech = stage.pop("output", None)
        return {
            "target_lang": target_lang,
            "speech_base64": base64.b64encode(speech).decode("ascii") if speech else None,
            **stage,
        }

    @app.post("/v1/speech-translate")
    async def speech_translate(
        request: Request,
        source_lang: str = Form(min_length=1, max_length=16),
        target_lang: str = Form(min_length=1, max_length=16),
        audio: UploadFile = File(...),
    ):
        reg: LanguageRegistry = app.state.registry
        for lang in (source_lang, target_lang):
            if reg.get(lang) is None:
                return _error(400, "unknown_language", f"Unknown language id: {lang}")
        if source_lang == target_lang:
            return _error(400, "identical_languages", "source_lang and target_lang must differ")
        if not reg.has_pair(source_lang, target_lang):
            return _error(400, "unsupported_pair", "This language pair is not configured")

        stages: dict[str, dict] = {}
        try:
            audio_bytes = await read_audio(audio, request)
        except TooLarge:
            return _error(413, "audio_too_large", f"Audio must be at most {app.state.max_audio_bytes} bytes.")

        run = _run_stage
        asr_stage = run("asr", source_lang, lambda: app.state.asr.transcribe(audio_bytes, source_lang)) if app.state.asr else {"status": "unavailable", "message": "No ASR provider configured."}
        stages["asr"] = {k: v for k, v in asr_stage.items() if k != "output"}
        transcript = asr_stage.get("output")

        mt_stage: dict = {"status": "skipped", "message": "No transcript to translate."}
        translation = None
        if transcript:
            mt_stage = run("mt", source_lang, lambda: app.state.provider.translate(transcript, source_lang, target_lang)) if app.state.provider else {"status": "unavailable", "message": "No translation provider configured."}
            translation = mt_stage.get("output")
        stages["mt"] = {k: v for k, v in mt_stage.items() if k != "output"}

        tts_stage: dict = {"status": "skipped", "message": "No translation to speak."}
        if translation:
            tts_stage = run("tts", target_lang, lambda: app.state.tts.synthesize(translation, target_lang)) if app.state.tts else {"status": "unavailable", "message": "No TTS provider configured."}
        stages["tts"] = {k: v for k, v in tts_stage.items() if k != "output"}
        speech = tts_stage.get("output")

        return {
            "source_lang": source_lang,
            "target_lang": target_lang,
            "transcript": transcript,
            "translation": translation,
            "speech_base64": base64.b64encode(speech).decode("ascii") if speech else None,
            "stages": stages,
        }

    # Test-build PWA shell (REMEMBER.md A3). Static files only; the page calls the API above.
    web_dir = Path(__file__).resolve().parents[2] / "web"
    if web_dir.is_dir():
        app.mount("/app", StaticFiles(directory=web_dir, html=True), name="app")

    return app


app = create_app()
