from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


class OpenAIResponsesClient:
    def __init__(self, model: str = "gpt-4.1") -> None:
        self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.model = os.getenv("OPENAI_MODEL", model).strip() or model

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def generate_json(
        self,
        *,
        instructions: str,
        prompt: str,
        schema_name: str,
        schema: dict[str, Any],
    ) -> dict[str, Any]:
        if not self.available:
            raise RuntimeError("OPENAI_API_KEY 未配置，无法调用 OpenAI 模式。")

        payload = {
            "model": self.model,
            "instructions": instructions,
            "input": prompt,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "strict": True,
                    "schema": schema,
                }
            },
        }
        request = urllib.request.Request(
            url="https://api.openai.com/v1/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"OpenAI 请求失败: {exc.code} {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"OpenAI 网络请求失败: {exc.reason}") from exc

        raw_text = data.get("output_text")
        if not raw_text:
            raw_text = _flatten_output_text(data)
        if not raw_text:
            raise RuntimeError(f"OpenAI 返回中没有可解析文本: {data}")
        return json.loads(raw_text)


def _flatten_output_text(payload: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text" and content.get("text"):
                parts.append(content["text"])
    return "".join(parts)
