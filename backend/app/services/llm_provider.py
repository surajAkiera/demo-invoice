"""
LLM Provider — Multi-Provider AI Interface
Aarama E-Invoicing Platform · Session 11

Supports:
  - Groq (default) — fast inference, llama-3.3-70b-versatile
  - Anthropic (fallback) — claude-sonnet-4-20250514
  - Provider-agnostic interface via LLMProvider ABC

All providers implement the same call(system, user) -> str interface.
Async variants available for FastAPI integration.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
import json
import logging
import os
import time
from typing import Optional

import httpx

logger = logging.getLogger("aarama.llm")


# ═══════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════

class ProviderName(Enum):
    GROQ = "groq"
    ANTHROPIC = "anthropic"


@dataclass
class LLMConfig:
    """Configuration for LLM providers."""
    provider: ProviderName = ProviderName.GROQ
    # Groq
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    # Anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"
    anthropic_base_url: str = "https://api.anthropic.com/v1"
    # Shared
    max_tokens: int = 4096
    temperature: float = 0.1          # Low temp for structured JSON output
    timeout: float = 30.0
    max_retries: int = 2
    retry_delay: float = 1.0          # Seconds between retries
    # Fallback
    enable_fallback: bool = True      # If primary fails, try secondary
    fallback_provider: ProviderName = ProviderName.ANTHROPIC

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Load config from environment variables."""
        provider_str = os.getenv("LLM_PROVIDER", "groq").lower()
        provider = ProviderName.GROQ if provider_str == "groq" else ProviderName.ANTHROPIC

        fallback_str = os.getenv("LLM_FALLBACK_PROVIDER", "anthropic").lower()
        fallback = ProviderName.ANTHROPIC if fallback_str == "anthropic" else ProviderName.GROQ

        return cls(
            provider=provider,
            groq_api_key=os.getenv("GROQ_API_KEY", ""),
            groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
            anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4096")),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.1")),
            timeout=float(os.getenv("LLM_TIMEOUT", "30")),
            max_retries=int(os.getenv("LLM_MAX_RETRIES", "2")),
            enable_fallback=os.getenv("LLM_ENABLE_FALLBACK", "true").lower() == "true",
            fallback_provider=fallback,
        )


@dataclass
class LLMResponse:
    """Standardized response from any LLM provider."""
    text: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    cached: bool = False
    error: Optional[str] = None


# ═══════════════════════════════════════════════════════════
# ABSTRACT PROVIDER
# ═══════════════════════════════════════════════════════════

class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def call(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Synchronous LLM call."""
        ...

    @abstractmethod
    async def acall(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Async LLM call."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        ...

    def is_configured(self) -> bool:
        """Check if provider has required API key."""
        return True


# ═══════════════════════════════════════════════════════════
# GROQ PROVIDER (DEFAULT)
# ═══════════════════════════════════════════════════════════

class GroqProvider(LLMProvider):
    """
    Groq Cloud — ultra-fast LLM inference.
    Uses OpenAI-compatible API with Groq-specific models.
    Default model: llama-3.3-70b-versatile (excellent for structured JSON).
    """

    def __init__(self, config: LLMConfig):
        self.config = config
        self._api_key = config.groq_api_key
        self._model = config.groq_model
        self._base_url = config.groq_base_url

    @property
    def provider_name(self) -> str:
        return "groq"

    @property
    def model_name(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def _build_payload(self, system_prompt: str, user_prompt: str) -> dict:
        return {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "response_format": {"type": "json_object"},
        }

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    def _parse_response(self, data: dict, latency_ms: float) -> LLMResponse:
        choice = data.get("choices", [{}])[0]
        message = choice.get("message", {})
        usage = data.get("usage", {})
        return LLMResponse(
            text=message.get("content", ""),
            model=data.get("model", self._model),
            provider="groq",
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            latency_ms=latency_ms,
        )

    def call(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        url = f"{self._base_url}/chat/completions"
        payload = self._build_payload(system_prompt, user_prompt)
        last_error = None

        for attempt in range(self.config.max_retries + 1):
            try:
                t0 = time.monotonic()
                with httpx.Client(timeout=self.config.timeout) as client:
                    resp = client.post(url, json=payload, headers=self._headers())
                latency = (time.monotonic() - t0) * 1000

                if resp.status_code == 200:
                    return self._parse_response(resp.json(), latency)

                # Rate limit — retry with backoff
                if resp.status_code == 429:
                    retry_after = float(resp.headers.get("retry-after", self.config.retry_delay * (attempt + 1)))
                    logger.warning(f"Groq rate limited, retry in {retry_after}s (attempt {attempt + 1})")
                    time.sleep(retry_after)
                    continue

                last_error = f"Groq API error {resp.status_code}: {resp.text[:200]}"
                logger.error(last_error)

            except httpx.TimeoutException:
                last_error = f"Groq timeout after {self.config.timeout}s (attempt {attempt + 1})"
                logger.warning(last_error)
            except Exception as e:
                last_error = f"Groq request failed: {str(e)[:200]}"
                logger.error(last_error)

            if attempt < self.config.max_retries:
                time.sleep(self.config.retry_delay * (attempt + 1))

        return LLMResponse(text="", model=self._model, provider="groq", error=last_error)

    async def acall(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        url = f"{self._base_url}/chat/completions"
        payload = self._build_payload(system_prompt, user_prompt)
        last_error = None

        for attempt in range(self.config.max_retries + 1):
            try:
                t0 = time.monotonic()
                async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                    resp = await client.post(url, json=payload, headers=self._headers())
                latency = (time.monotonic() - t0) * 1000

                if resp.status_code == 200:
                    return self._parse_response(resp.json(), latency)

                if resp.status_code == 429:
                    import asyncio
                    retry_after = float(resp.headers.get("retry-after", self.config.retry_delay * (attempt + 1)))
                    logger.warning(f"Groq rate limited, async retry in {retry_after}s")
                    await asyncio.sleep(retry_after)
                    continue

                last_error = f"Groq API error {resp.status_code}: {resp.text[:200]}"
                logger.error(last_error)

            except httpx.TimeoutException:
                last_error = f"Groq timeout after {self.config.timeout}s (attempt {attempt + 1})"
                logger.warning(last_error)
            except Exception as e:
                last_error = f"Groq async request failed: {str(e)[:200]}"
                logger.error(last_error)

            if attempt < self.config.max_retries:
                import asyncio
                await asyncio.sleep(self.config.retry_delay * (attempt + 1))

        return LLMResponse(text="", model=self._model, provider="groq", error=last_error)


# ═══════════════════════════════════════════════════════════
# ANTHROPIC PROVIDER (FALLBACK)
# ═══════════════════════════════════════════════════════════

class AnthropicProvider(LLMProvider):
    """
    Anthropic Claude — high-quality reasoning, excellent for complex analysis.
    Uses Anthropic Messages API v1.
    """

    def __init__(self, config: LLMConfig):
        self.config = config
        self._api_key = config.anthropic_api_key
        self._model = config.anthropic_model
        self._base_url = config.anthropic_base_url

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def model_name(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        return bool(self._api_key)

    def _build_payload(self, system_prompt: str, user_prompt: str) -> dict:
        return {
            "model": self._model,
            "max_tokens": self.config.max_tokens,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.config.temperature,
        }

    def _headers(self) -> dict:
        return {
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

    def _parse_response(self, data: dict, latency_ms: float) -> LLMResponse:
        content_blocks = data.get("content", [])
        text = ""
        for block in content_blocks:
            if block.get("type") == "text":
                text += block.get("text", "")
        usage = data.get("usage", {})
        return LLMResponse(
            text=text,
            model=data.get("model", self._model),
            provider="anthropic",
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            latency_ms=latency_ms,
        )

    def call(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        url = f"{self._base_url}/messages"
        payload = self._build_payload(system_prompt, user_prompt)
        last_error = None

        for attempt in range(self.config.max_retries + 1):
            try:
                t0 = time.monotonic()
                with httpx.Client(timeout=self.config.timeout) as client:
                    resp = client.post(url, json=payload, headers=self._headers())
                latency = (time.monotonic() - t0) * 1000

                if resp.status_code == 200:
                    return self._parse_response(resp.json(), latency)

                if resp.status_code == 429:
                    retry_after = float(resp.headers.get("retry-after", self.config.retry_delay * (attempt + 1)))
                    logger.warning(f"Anthropic rate limited, retry in {retry_after}s")
                    time.sleep(retry_after)
                    continue

                last_error = f"Anthropic API error {resp.status_code}: {resp.text[:200]}"
                logger.error(last_error)

            except httpx.TimeoutException:
                last_error = f"Anthropic timeout after {self.config.timeout}s"
                logger.warning(last_error)
            except Exception as e:
                last_error = f"Anthropic request failed: {str(e)[:200]}"
                logger.error(last_error)

            if attempt < self.config.max_retries:
                time.sleep(self.config.retry_delay * (attempt + 1))

        return LLMResponse(text="", model=self._model, provider="anthropic", error=last_error)

    async def acall(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        url = f"{self._base_url}/messages"
        payload = self._build_payload(system_prompt, user_prompt)
        last_error = None

        for attempt in range(self.config.max_retries + 1):
            try:
                t0 = time.monotonic()
                async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                    resp = await client.post(url, json=payload, headers=self._headers())
                latency = (time.monotonic() - t0) * 1000

                if resp.status_code == 200:
                    return self._parse_response(resp.json(), latency)

                if resp.status_code == 429:
                    import asyncio
                    retry_after = float(resp.headers.get("retry-after", self.config.retry_delay * (attempt + 1)))
                    await asyncio.sleep(retry_after)
                    continue

                last_error = f"Anthropic API error {resp.status_code}: {resp.text[:200]}"
                logger.error(last_error)

            except httpx.TimeoutException:
                last_error = f"Anthropic async timeout after {self.config.timeout}s"
                logger.warning(last_error)
            except Exception as e:
                last_error = f"Anthropic async request failed: {str(e)[:200]}"
                logger.error(last_error)

            if attempt < self.config.max_retries:
                import asyncio
                await asyncio.sleep(self.config.retry_delay * (attempt + 1))

        return LLMResponse(text="", model=self._model, provider="anthropic", error=last_error)


# ═══════════════════════════════════════════════════════════
# PROVIDER REGISTRY + FACTORY
# ═══════════════════════════════════════════════════════════

_PROVIDERS: dict[ProviderName, type[LLMProvider]] = {
    ProviderName.GROQ: GroqProvider,
    ProviderName.ANTHROPIC: AnthropicProvider,
}


def create_provider(config: LLMConfig) -> LLMProvider:
    """Create primary LLM provider from config."""
    cls = _PROVIDERS[config.provider]
    return cls(config)


def create_fallback_provider(config: LLMConfig) -> Optional[LLMProvider]:
    """Create fallback provider if configured."""
    if not config.enable_fallback:
        return None
    if config.fallback_provider == config.provider:
        return None
    cls = _PROVIDERS[config.fallback_provider]
    provider = cls(config)
    return provider if provider.is_configured() else None


# ═══════════════════════════════════════════════════════════
# RESILIENT CLIENT (primary + fallback)
# ═══════════════════════════════════════════════════════════

class ResilientLLMClient:
    """
    Production LLM client with automatic fallback.

    Usage:
        config = LLMConfig.from_env()
        client = ResilientLLMClient(config)
        response = client.call("You are...", "Analyze this...")
        # or async:
        response = await client.acall("You are...", "Analyze this...")
    """

    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or LLMConfig.from_env()
        self.primary = create_provider(self.config)
        self.fallback = create_fallback_provider(self.config)
        self._call_count = 0
        self._fallback_count = 0
        self._error_count = 0

    @property
    def stats(self) -> dict:
        return {
            "calls": self._call_count,
            "fallbacks": self._fallback_count,
            "errors": self._error_count,
            "primary": self.primary.provider_name,
            "primary_model": self.primary.model_name,
            "fallback": self.fallback.provider_name if self.fallback else None,
            "primary_configured": self.primary.is_configured(),
            "fallback_configured": self.fallback.is_configured() if self.fallback else False,
        }

    def is_configured(self) -> bool:
        """At least one provider must have an API key."""
        if self.primary.is_configured():
            return True
        if self.fallback and self.fallback.is_configured():
            return True
        return False

    def call(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Synchronous call with automatic fallback."""
        self._call_count += 1

        # Try primary
        if self.primary.is_configured():
            response = self.primary.call(system_prompt, user_prompt)
            if not response.error:
                logger.info(
                    f"LLM call OK: {response.provider}/{response.model} "
                    f"({response.latency_ms:.0f}ms, {response.input_tokens}+{response.output_tokens} tokens)"
                )
                return response
            logger.warning(f"Primary ({self.primary.provider_name}) failed: {response.error}")

        # Try fallback
        if self.fallback and self.fallback.is_configured():
            self._fallback_count += 1
            logger.info(f"Falling back to {self.fallback.provider_name}")
            response = self.fallback.call(system_prompt, user_prompt)
            if not response.error:
                logger.info(f"Fallback OK: {response.provider}/{response.model} ({response.latency_ms:.0f}ms)")
                return response
            logger.error(f"Fallback ({self.fallback.provider_name}) also failed: {response.error}")

        self._error_count += 1
        return LLMResponse(
            text="", model="none", provider="none",
            error="All LLM providers failed. Check API keys and connectivity.",
        )

    async def acall(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Async call with automatic fallback."""
        self._call_count += 1

        if self.primary.is_configured():
            response = await self.primary.acall(system_prompt, user_prompt)
            if not response.error:
                logger.info(
                    f"LLM async call OK: {response.provider}/{response.model} "
                    f"({response.latency_ms:.0f}ms, {response.input_tokens}+{response.output_tokens} tokens)"
                )
                return response
            logger.warning(f"Primary async ({self.primary.provider_name}) failed: {response.error}")

        if self.fallback and self.fallback.is_configured():
            self._fallback_count += 1
            logger.info(f"Async fallback to {self.fallback.provider_name}")
            response = await self.fallback.acall(system_prompt, user_prompt)
            if not response.error:
                logger.info(f"Async fallback OK: {response.provider}/{response.model}")
                return response
            logger.error(f"Async fallback ({self.fallback.provider_name}) also failed: {response.error}")

        self._error_count += 1
        return LLMResponse(
            text="", model="none", provider="none",
            error="All LLM providers failed (async). Check API keys and connectivity.",
        )

    def call_simple(self, system_prompt: str, user_prompt: str) -> str:
        """
        Simple call returning just the text.
        Compatible with ai_exception_resolver's ai_call(system, user) -> str interface.
        Raises RuntimeError on failure.
        """
        response = self.call(system_prompt, user_prompt)
        if response.error:
            raise RuntimeError(response.error)
        return response.text

    async def acall_simple(self, system_prompt: str, user_prompt: str) -> str:
        """Async simple call returning just the text."""
        response = await self.acall(system_prompt, user_prompt)
        if response.error:
            raise RuntimeError(response.error)
        return response.text


# ═══════════════════════════════════════════════════════════
# SINGLETON (lazy init)
# ═══════════════════════════════════════════════════════════

_client: Optional[ResilientLLMClient] = None


def get_llm_client() -> ResilientLLMClient:
    """Get or create the global LLM client."""
    global _client
    if _client is None:
        _client = ResilientLLMClient()
    return _client


def reset_llm_client():
    """Reset the global client (for testing)."""
    global _client
    _client = None
