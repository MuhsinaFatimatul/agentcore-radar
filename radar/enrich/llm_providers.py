from __future__ import annotations
import json
import logging
import os
from abc import ABC, abstractmethod

log = logging.getLogger(__name__)


class LLMProvider(ABC):
    @abstractmethod
    def classify(self, prompt: str) -> str | None:
        ...

    @abstractmethod
    def tokens_used(self) -> int:
        ...


class BedrockProvider(LLMProvider):
    def __init__(self):
        import boto3
        self.client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ.get("AWS_REGION", "us-east-1"),
        )
        self.model_id = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-sonnet-4-20250514-v1:0")
        self._tokens = 0

    def classify(self, prompt: str) -> str | None:
        try:
            resp = self.client.invoke_model(
                modelId=self.model_id,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 1024,
                    "messages": [{"role": "user", "content": prompt}],
                }),
                contentType="application/json",
                accept="application/json",
            )
            body = json.loads(resp["body"].read())
            self._tokens += body.get("usage", {}).get("input_tokens", 0) + body.get("usage", {}).get("output_tokens", 0)
            return body.get("content", [{}])[0].get("text", "")
        except Exception as e:
            log.warning("[bedrock] LLM call failed: %s", e)
            return None

    def tokens_used(self) -> int:
        return self._tokens


class AnthropicProvider(LLMProvider):
    def __init__(self):
        import anthropic
        self.client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))
        self.model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        self._tokens = 0

    def classify(self, prompt: str) -> str | None:
        try:
            resp = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            self._tokens += resp.usage.input_tokens + resp.usage.output_tokens
            return resp.content[0].text
        except Exception as e:
            log.warning("[anthropic] LLM call failed: %s", e)
            return None

    def tokens_used(self) -> int:
        return self._tokens


class NoneProvider(LLMProvider):
    def classify(self, prompt: str) -> str | None:
        return None

    def tokens_used(self) -> int:
        return 0


def get_provider() -> LLMProvider:
    provider = os.environ.get("LLM_PROVIDER", "none").lower()
    if provider == "bedrock":
        return BedrockProvider()
    elif provider == "anthropic":
        return AnthropicProvider()
    else:
        return NoneProvider()
