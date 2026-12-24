"""The only door to the optional language model.

Handles budgets, per-person limits, retries, JSON extraction, validation, caching, fallback and logging.
Every caller must work without a model: `run` returns None whenever a valid answer is not available.
"""

import hashlib
import json
import logging
import time
from datetime import timedelta
from typing import Protocol, TypeVar

import httpx
from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.base import utcnow
from app.db.models import ModelCache, ModelCall
from app.llm.prompts import Prompt

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class ModelError(Exception):
    def __init__(self, status: str, detail: str = "", retryable: bool = False):
        super().__init__(detail or status)
        self.status = status
        self.retryable = retryable


class Completion(BaseModel):
    text: str
    input_tokens: int = 0
    output_tokens: int = 0


class ModelProvider(Protocol):
    name: str

    def complete(self, model: str, system: str, user: str) -> Completion: ...


class ChatCompletionsProvider:
    """Works with any endpoint that accepts the OpenAI chat-completions format, hosted or local."""

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.name = httpx.URL(settings.llm_base_url).host
        headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
        self._max_tokens = settings.llm_max_output_tokens
        self._client = httpx.Client(
            base_url=settings.llm_base_url.rstrip("/") + "/", headers=headers, timeout=settings.llm_timeout_seconds, transport=transport
        )

    def complete(self, model: str, system: str, user: str) -> Completion:
        body = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": self._max_tokens,
            "temperature": 0.2,
        }
        try:
            response = self._client.post("chat/completions", json=body)
        except httpx.TimeoutException as error:
            raise ModelError("timeout", retryable=True) from error
        except httpx.HTTPError as error:
            raise ModelError("unavailable", type(error).__name__, retryable=True) from error
        if response.status_code == 429:
            raise ModelError("rate_limited", retryable=True)
        if response.status_code in (401, 403):
            raise ModelError("auth_failed", f"HTTP {response.status_code}")
        if response.status_code >= 400:
            raise ModelError("provider_error", f"HTTP {response.status_code}", retryable=response.status_code >= 500)
        try:
            payload = response.json()
            choice = payload["choices"][0]
            text = choice["message"]["content"] or ""
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise ModelError("malformed", "unexpected response shape", retryable=True) from error
        usage = payload.get("usage") or {}
        completion = Completion(text=text, input_tokens=usage.get("prompt_tokens") or 0, output_tokens=usage.get("completion_tokens") or 0)
        if choice.get("finish_reason") == "length":
            raise ModelError("truncated", "the output limit was reached")
        return completion


def extract_json(text: str) -> dict:
    """Find the JSON object in a reply that may be wrapped in prose or a code fence."""
    start = text.find("{")
    if start < 0:
        raise ModelError("empty" if not text.strip() else "invalid_json", retryable=True)
    try:
        value, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError as error:
        raise ModelError("invalid_json", str(error)[:200], retryable=True) from error
    if not isinstance(value, dict):
        raise ModelError("invalid_json", "not an object", retryable=True)
    return value


class ModelGateway:
    def __init__(self, db: Session, provider: ModelProvider | None = None, settings: Settings | None = None, sleep=time.sleep):
        self.db = db
        self.settings = settings or get_settings()
        self._provider = provider
        self._sleep = sleep

    @property
    def enabled(self) -> bool:
        return self._provider is not None or self.settings.llm_enabled

    def provider(self) -> ModelProvider:
        if self._provider is None:
            self._provider = ChatCompletionsProvider(self.settings)
        return self._provider

    def allowed(self, user_id: str) -> bool:
        """Stop before spending: a daily money budget for everyone and a daily request limit per person."""
        since = utcnow() - timedelta(days=1)
        spent = self.db.scalar(select(func.coalesce(func.sum(ModelCall.estimated_cost_usd), 0.0)).where(ModelCall.created_at >= since))
        if spent >= self.settings.llm_daily_budget_usd:
            return False
        used = self.db.scalar(select(func.count()).select_from(ModelCall).where(ModelCall.created_at >= since, ModelCall.user_id == user_id))
        return used < self.settings.llm_daily_requests_per_user

    def run(self, prompt: Prompt, schema: type[T], user_id: str, cache: bool = True, **values: str) -> tuple[T, str] | None:
        """Return (validated output, model name), or None when the caller should use its own fallback."""
        if not self.enabled:
            return None
        body = prompt.template.format(**{k: str(v).replace("<data>", "").replace("</data>", "") for k, v in values.items()})
        for index, model in enumerate(m for m in (self.settings.llm_model, self.settings.llm_fallback_model) if m):
            key = hashlib.sha256(f"{prompt.task}|{prompt.version}|{model}|{body}".encode()).hexdigest()
            if cache and (hit := self.db.get(ModelCache, key)):
                return schema.model_validate(hit.output), model
            result = self._try_model(prompt, schema, model, body, user_id, is_fallback=index > 0)
            if result is not None:
                if cache and self.db.get(ModelCache, key) is None:
                    self.db.add(ModelCache(key=key, task=prompt.task, model=model, output=result.model_dump(mode="json")))
                    self.db.commit()
                return result, model
        return None

    def _try_model(self, prompt: Prompt, schema: type[T], model: str, body: str, user_id: str, is_fallback: bool) -> T | None:
        for attempt in range(1, self.settings.llm_max_retries + 2):
            if not self.allowed(user_id):
                logger.warning("model budget or limit reached", extra={"task": prompt.task})
                return None
            call = ModelCall(user_id=user_id, task=prompt.task, prompt_version=prompt.version, provider=self.provider().name, model=model, is_fallback=is_fallback, attempt=attempt, status="ok")
            started = time.perf_counter()
            retry = False
            output: T | None = None
            try:
                completion = self.provider().complete(model, prompt.system, body)
                call.input_tokens, call.output_tokens = completion.input_tokens, completion.output_tokens
                call.estimated_cost_usd = (
                    completion.input_tokens * self.settings.llm_input_cost_per_million + completion.output_tokens * self.settings.llm_output_cost_per_million
                ) / 1_000_000
                output = schema.model_validate(extract_json(completion.text))
            except ValidationError as error:
                call.status, retry = "invalid_schema", True
                call.error = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['type']}" for e in error.errors()[:5])[:400]
            except ModelError as error:
                call.status, retry, call.error = error.status, error.retryable, str(error)[:400]
            call.latency_ms = int((time.perf_counter() - started) * 1000)
            self.db.add(call)
            self.db.commit()
            if output is not None:
                return output
            if not retry:
                return None
            if attempt <= self.settings.llm_max_retries:
                self._sleep(0.5 * 2**attempt)
        return None
