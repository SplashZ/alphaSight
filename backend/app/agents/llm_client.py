from __future__ import annotations

import json
import logging
import re
from typing import Type, TypeVar
from urllib.parse import urlparse

from openai import AsyncOpenAI
from pydantic import BaseModel

from app.config import RuntimeConfig
from app.security import redact_secrets

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


def _extract_json_text(raw: str) -> str:
    text = raw.strip()
    # Strip markdown code fences if present
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    # Find outermost JSON object
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


class LLMClient:
    """Unified OpenAI-compatible async LLM client with strict Pydantic JSON parsing."""

    def __init__(self, config: RuntimeConfig) -> None:
        self.config = config
        api_key = config.llm_api_key.strip() or "ollama"
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=config.llm_base_url.strip(),
            timeout=float(config.llm_timeout_seconds),
        )

    @property
    def is_configured(self) -> bool:
        # Local Ollama does not require a real API key (strict hostname check)
        host = (urlparse(self.config.llm_base_url.strip()).hostname or "").lower()
        if host in ("localhost", "127.0.0.1", "::1"):
            return bool(self.config.llm_model.strip())
        return bool(self.config.llm_api_key.strip() and self.config.llm_model.strip())

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_cls: Type[T],
        max_retries: int = 1,
    ) -> T:
        last_error: Exception | None = None
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        for attempt in range(max_retries + 1):
            try:
                content = await self._call_chat(messages)
                json_str = _extract_json_text(content)
                parsed = json.loads(json_str)
                return schema_cls.model_validate(parsed)
            except Exception as exc:
                last_error = exc
                safe_err = redact_secrets(str(exc), [self.config.llm_api_key])
                logger.warning(
                    "LLM JSON parse attempt %d/%d failed for %s: %s",
                    attempt + 1,
                    max_retries + 1,
                    schema_cls.__name__,
                    safe_err,
                )
                if attempt < max_retries:
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                f"你上一次的输出无法通过 JSON 结构校验（错误：{exc}）。"
                                "请严格按照要求的 JSON Schema 仅输出合法的单个 JSON 对象，不要包含任何多余文字或注释。"
                            ),
                        }
                    )

        assert last_error is not None
        raise last_error

    async def _call_chat(self, messages: list[dict[str, str]]) -> str:
        # Some OpenAI-compatible gateways reject response_format; retry without it on 400
        try:
            resp = await self.client.chat.completions.create(
                model=self.config.llm_model,
                messages=messages,  # type: ignore[arg-type]
                temperature=self.config.llm_temperature,
                response_format={"type": "json_object"},
            )
            return resp.choices[0].message.content or ""
        except Exception as exc:
            err_msg = str(exc).lower()
            if "response_format" in err_msg or "json_object" in err_msg or "400" in err_msg:
                resp = await self.client.chat.completions.create(
                    model=self.config.llm_model,
                    messages=messages,  # type: ignore[arg-type]
                    temperature=self.config.llm_temperature,
                )
                return resp.choices[0].message.content or ""
            raise

    async def test_connection(self) -> tuple[bool, str]:
        if not self.is_configured:
            return False, "请先填写有效的 API Key（本地 Ollama 模型除外）和模型名称。"
        try:
            resp = await self.client.chat.completions.create(
                model=self.config.llm_model,
                messages=[{"role": "user", "content": "请回复 OK"}],
                max_tokens=16,
                temperature=0.0,
            )
            reply = (resp.choices[0].message.content or "").strip()
            return True, f"连接成功！模型 {self.config.llm_model} 响应：{reply[:40]}"
        except Exception as exc:
            safe_err = redact_secrets(str(exc), [self.config.llm_api_key])
            return False, f"连接失败：{safe_err}"
