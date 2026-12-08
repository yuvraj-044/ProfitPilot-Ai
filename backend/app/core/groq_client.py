"""Central asynchronous Groq API client and configuration status checker.

Uses the official Groq Python SDK exclusively. Never exposes or logs API keys.
"""

import logging
from typing import Any, Literal

from groq import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AsyncGroq,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
)

from app.core.config import Settings, get_settings
from app.schemas.health import GroqConfigStatus

logger = logging.getLogger(__name__)


class GroqClientError(Exception):
    """Base exception for Groq client errors with safe public messages."""

    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GroqConfigurationError(GroqClientError):
    """Raised when GROQ_API_KEY or GROQ_MODEL is missing or invalidly configured."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=503)


class GroqAuthenticationError(GroqClientError):
    """Raised when Groq rejects the provided API key."""

    def __init__(self, message: str = "Groq authentication failed.") -> None:
        super().__init__(message, status_code=401)


class GroqRateLimitError(GroqClientError):
    """Raised when Groq rate limits are exceeded."""

    def __init__(self, message: str = "Groq API rate limit exceeded.") -> None:
        super().__init__(message, status_code=429)


class GroqModelUnavailableError(GroqClientError):
    """Raised when the configured GROQ_MODEL is unavailable or unsupported."""

    def __init__(self, message: str = "Configured Groq model is unavailable.") -> None:
        super().__init__(message, status_code=400)


class GroqNetworkError(GroqClientError):
    """Raised on Groq network timeouts or connectivity failures."""

    def __init__(self, message: str = "Unable to reach Groq API.") -> None:
        super().__init__(message, status_code=503)


def normalize_groq_sdk_base_url(configured_base_url: str) -> str:
    """Normalize GROQ_BASE_URL for the official Groq Python SDK.

    The official groq SDK appends `/openai/v1/...` to `base_url` internally, so a
    configured URL ending in `/openai/v1` must have that suffix stripped before
    passing it to AsyncGroq to avoid double `/openai/v1/openai/v1` request paths.
    """
    cleaned = configured_base_url.strip().rstrip("/")
    cleaned = cleaned.removesuffix("/openai/v1")
    return cleaned or "https://api.groq.com"


class GroqClient:
    """Central wrapper around official AsyncGroq client."""

    def __init__(
        self,
        settings: Settings | None = None,
        client: AsyncGroq | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._api_key = (self._settings.groq_api_key or "").strip()
        self._model = (self._settings.groq_model or "").strip()
        self._base_url = (
            self._settings.groq_base_url or "https://api.groq.com/openai/v1"
        ).strip()
        self._timeout = float(self._settings.groq_timeout_seconds)
        self._max_retries = int(self._settings.groq_max_retries)
        self._client: AsyncGroq | None = client

    @property
    def model(self) -> str:
        """Return configured GROQ_MODEL (empty string if unset)."""
        return self._model

    @property
    def base_url(self) -> str:
        """Return configured GROQ_BASE_URL."""
        return self._base_url

    def get_config_status(self) -> GroqConfigStatus:
        """Return non-secret Groq configuration status without making any LLM call."""
        api_key_present = bool(self._api_key)
        model_configured = bool(self._model)

        status: Literal["configured", "partially_configured", "unconfigured"]
        if api_key_present and model_configured:
            status = "configured"
            configured = True
            message = "Groq API key and model are configured."
        elif api_key_present or model_configured:
            status = "partially_configured"
            configured = False
            missing_parts = []
            if not api_key_present:
                missing_parts.append("GROQ_API_KEY")
            if not model_configured:
                missing_parts.append("GROQ_MODEL")
            message = f"Groq partially configured; missing {', '.join(missing_parts)}."
        else:
            status = "unconfigured"
            configured = False
            message = "Groq is not configured (GROQ_API_KEY and GROQ_MODEL are unset)."

        return GroqConfigStatus(
            provider="groq",
            configured=configured,
            api_key_present=api_key_present,
            model_configured=model_configured,
            model=self._model or None,
            base_url=self._base_url,
            status=status,
            message=message,
        )

    def _get_or_create_client(self) -> AsyncGroq:
        """Validate required configuration and return an AsyncGroq instance."""
        if not self._api_key:
            raise GroqConfigurationError(
                "GROQ_API_KEY is not configured in the backend environment."
            )
        if not self._model:
            raise GroqConfigurationError(
                "GROQ_MODEL is not configured in the backend environment."
            )
        if self._client is None:
            self._client = AsyncGroq(
                api_key=self._api_key,
                base_url=normalize_groq_sdk_base_url(self._base_url),
                timeout=self._timeout,
                max_retries=self._max_retries,
            )
        return self._client

    async def chat_completion(
        self,
        messages: list[dict[str, Any]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        tools: list[dict[str, Any]] | None = None,
        supports_tools: bool = False,
        response_format: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an async Groq chat completion with safe error translation.

        Tool calling is only forwarded when both `tools` is provided and
        `supports_tools=True`, avoiding assumptions about model capability.
        If `response_format` is rejected by a model, retries once without it.
        """
        client = self._get_or_create_client()

        request_kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if tools and supports_tools:
            request_kwargs["tools"] = tools
        if response_format is not None:
            request_kwargs["response_format"] = response_format

        try:
            response = await client.chat.completions.create(**request_kwargs)
        except BadRequestError as exc:
            detail = str(exc).lower()
            if response_format is not None and ("response_format" in detail or "json" in detail):
                fallback_kwargs = dict(request_kwargs)
                fallback_kwargs.pop("response_format", None)
                try:
                    response = await client.chat.completions.create(**fallback_kwargs)
                except BadRequestError as inner_exc:
                    raise GroqClientError(
                        "Groq rejected the chat completion request.", status_code=400
                    ) from inner_exc
            elif "model" in detail or "decommissioned" in detail:
                raise GroqModelUnavailableError(
                    f"Configured Groq model '{self._model}' is unavailable or unsupported."
                ) from exc
            else:
                logger.warning("Groq bad request error: %s", exc.__class__.__name__)
                raise GroqClientError(
                    "Groq rejected the chat completion request.", status_code=400
                ) from exc
        except (AuthenticationError, PermissionDeniedError) as exc:
            logger.warning("Groq authentication error: %s", exc.__class__.__name__)
            raise GroqAuthenticationError(
                "Groq API authentication failed. Verify GROQ_API_KEY."
            ) from exc
        except RateLimitError as exc:
            logger.warning("Groq rate limit reached: %s", exc.__class__.__name__)
            raise GroqRateLimitError(
                "Groq API rate limit exceeded. Please retry later."
            ) from exc
        except NotFoundError as exc:
            logger.warning("Groq model not found: %s", self._model)
            raise GroqModelUnavailableError(
                f"Configured Groq model '{self._model}' was not found or is unavailable."
            ) from exc
        except (APITimeoutError, APIConnectionError) as exc:
            logger.warning("Groq network error: %s", exc.__class__.__name__)
            raise GroqNetworkError(
                "Network error or timeout while communicating with Groq API."
            ) from exc
        except APIStatusError as exc:
            logger.warning("Groq API status error: %s", exc.status_code)
            raise GroqClientError(
                f"Groq API returned unexpected status {exc.status_code}.",
                status_code=503,
            ) from exc
        except APIError as exc:
            logger.warning("Groq API error: %s", exc.__class__.__name__)
            raise GroqClientError(
                "Unexpected error while communicating with Groq API.",
                status_code=503,
            ) from exc

        choice = response.choices[0]
        return {
            "model": getattr(response, "model", self._model),
            "content": choice.message.content or "",
            "finish_reason": getattr(choice, "finish_reason", None),
        }

    async def close(self) -> None:
        """Close underlying async HTTP resources if initialized."""
        if self._client is not None:
            await self._client.close()
            self._client = None


def get_groq_client() -> GroqClient:
    """Factory returning a GroqClient bound to current settings."""
    return GroqClient(settings=get_settings())
