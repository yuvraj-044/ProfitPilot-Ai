"""Mocked unit tests for the central Groq client (zero real Groq API calls)."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from groq import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    RateLimitError,
)

from app.core.config import Settings
from app.core.groq_client import (
    GroqAuthenticationError,
    GroqClient,
    GroqConfigurationError,
    GroqModelUnavailableError,
    GroqNetworkError,
    GroqRateLimitError,
    normalize_groq_sdk_base_url,
)


def _make_settings(**overrides) -> Settings:
    defaults = {
        "GROQ_API_KEY": "gsk_test_fake_key_never_logged",
        "GROQ_MODEL": "llama-3.3-70b-versatile",
        "GROQ_BASE_URL": "https://api.groq.com/openai/v1",
        "GROQ_TIMEOUT_SECONDS": 15.0,
        "GROQ_MAX_RETRIES": 1,
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _fake_httpx_response(status_code: int) -> httpx.Response:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return httpx.Response(status_code=status_code, request=request)


def test_base_url_normalization_strips_sdk_suffix() -> None:
    """Ensure /openai/v1 is stripped when passed to AsyncGroq to prevent double paths."""
    assert (
        normalize_groq_sdk_base_url("https://api.groq.com/openai/v1")
        == "https://api.groq.com"
    )
    assert (
        normalize_groq_sdk_base_url("https://api.groq.com/openai/v1/")
        == "https://api.groq.com"
    )
    assert normalize_groq_sdk_base_url("https://api.groq.com") == "https://api.groq.com"


def test_missing_groq_configuration_reports_unconfigured() -> None:
    """Missing key and model report unconfigured without raising or leaking secrets."""
    client = GroqClient(settings=_make_settings(GROQ_API_KEY="", GROQ_MODEL=""))
    status = client.get_config_status()
    assert status.configured is False
    assert status.api_key_present is False
    assert status.model_configured is False
    assert status.status == "unconfigured"
    assert status.model is None


def test_partial_groq_configuration_reports_partially_configured() -> None:
    """Missing model or missing key reports partially_configured without leaking key."""
    client = GroqClient(settings=_make_settings(GROQ_MODEL=""))
    status = client.get_config_status()
    assert status.configured is False
    assert status.api_key_present is True
    assert status.model_configured is False
    assert status.status == "partially_configured"
    assert "gsk_test_fake_key_never_logged" not in status.model_dump_json()


@pytest.mark.asyncio
async def test_chat_completion_raises_when_api_key_missing() -> None:
    """Calling chat_completion without GROQ_API_KEY raises GroqConfigurationError."""
    client = GroqClient(settings=_make_settings(GROQ_API_KEY=""))
    with pytest.raises(GroqConfigurationError):
        await client.chat_completion([{"role": "user", "content": "Hello"}])


@pytest.mark.asyncio
async def test_chat_completion_raises_when_model_missing() -> None:
    """Calling chat_completion without GROQ_MODEL raises GroqConfigurationError."""
    client = GroqClient(settings=_make_settings(GROQ_MODEL=""))
    with pytest.raises(GroqConfigurationError):
        await client.chat_completion([{"role": "user", "content": "Hello"}])


@pytest.mark.asyncio
async def test_chat_completion_success_and_tool_guard() -> None:
    """Mocked completion uses GROQ_MODEL and omits tools unless supports_tools=True."""
    mock_sdk = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock(
                    return_value=SimpleNamespace(
                        model="llama-3.3-70b-versatile",
                        choices=[
                            SimpleNamespace(
                                message=SimpleNamespace(content="Mocked insight"),
                                finish_reason="stop",
                            )
                        ],
                    )
                )
            )
        )
    )
    client = GroqClient(settings=_make_settings(), client=mock_sdk)
    tools = [{"type": "function", "function": {"name": "get_kpis"}}]

    result = await client.chat_completion(
        [{"role": "user", "content": "Summarize"}],
        tools=tools,
        supports_tools=False,
    )

    assert result["content"] == "Mocked insight"
    assert result["model"] == "llama-3.3-70b-versatile"
    call_kwargs = mock_sdk.chat.completions.create.call_args.kwargs
    assert call_kwargs["model"] == "llama-3.3-70b-versatile"
    assert "tools" not in call_kwargs

    # When supports_tools=True, tools are forwarded
    await client.chat_completion(
        [{"role": "user", "content": "Summarize"}],
        tools=tools,
        supports_tools=True,
    )
    call_kwargs_with_tools = mock_sdk.chat.completions.create.call_args.kwargs
    assert call_kwargs_with_tools["tools"] == tools


@pytest.mark.asyncio
async def test_chat_completion_handles_invalid_api_key() -> None:
    """AuthenticationError from Groq SDK translates into GroqAuthenticationError."""
    err = AuthenticationError(
        message="Invalid API Key",
        response=_fake_httpx_response(401),
        body={"error": {"message": "Invalid API Key"}},
    )
    mock_sdk = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=AsyncMock(side_effect=err))
        )
    )
    client = GroqClient(settings=_make_settings(), client=mock_sdk)
    with pytest.raises(GroqAuthenticationError):
        await client.chat_completion([{"role": "user", "content": "Hello"}])


@pytest.mark.asyncio
async def test_chat_completion_handles_rate_limit() -> None:
    """RateLimitError from Groq SDK translates into GroqRateLimitError."""
    err = RateLimitError(
        message="Rate limit exceeded",
        response=_fake_httpx_response(429),
        body={"error": {"message": "Rate limit exceeded"}},
    )
    mock_sdk = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=AsyncMock(side_effect=err))
        )
    )
    client = GroqClient(settings=_make_settings(), client=mock_sdk)
    with pytest.raises(GroqRateLimitError):
        await client.chat_completion([{"role": "user", "content": "Hello"}])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "sdk_error",
    [
        NotFoundError(
            message="Model not found",
            response=_fake_httpx_response(404),
            body={"error": {"message": "The model does not exist"}},
        ),
        BadRequestError(
            message="model_decommissioned",
            response=_fake_httpx_response(400),
            body={"error": {"message": "The model has been decommissioned"}},
        ),
    ],
)
async def test_chat_completion_handles_unavailable_model(sdk_error) -> None:
    """Unavailable or decommissioned model errors translate to GroqModelUnavailableError."""
    mock_sdk = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=AsyncMock(side_effect=sdk_error))
        )
    )
    client = GroqClient(settings=_make_settings(GROQ_MODEL="old-model"), client=mock_sdk)
    with pytest.raises(GroqModelUnavailableError):
        await client.chat_completion([{"role": "user", "content": "Hello"}])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "network_error",
    [
        APITimeoutError(
            request=httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        ),
        APIConnectionError(
            request=httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        ),
    ],
)
async def test_chat_completion_handles_network_errors(network_error) -> None:
    """Network timeouts and connection errors translate to GroqNetworkError."""
    mock_sdk = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=AsyncMock(side_effect=network_error))
        )
    )
    client = GroqClient(settings=_make_settings(), client=mock_sdk)
    with pytest.raises(GroqNetworkError):
        await client.chat_completion([{"role": "user", "content": "Hello"}])
