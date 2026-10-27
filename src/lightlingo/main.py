"""LightLingo API. Never fabricates translations: no provider means status 'unavailable'."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from lightlingo.languages import LanguageRegistry, load_registry
from lightlingo.providers.base import ProviderError, ProviderUnavailable, TranslationProvider
from lightlingo.schemas import HealthResponse, TranslateRequest, TranslateResponse, TranslateStatus


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def create_app(
    registry: LanguageRegistry | None = None,
    provider: TranslationProvider | None = None,
) -> FastAPI:
    app = FastAPI(title="LightLingo", version="0.0.1")
    app.state.registry = registry or load_registry()
    app.state.provider = provider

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

    return app


app = create_app()
