"""Ollama request and response models."""

from pydantic import BaseModel, Field


class OllamaChatMessage(BaseModel):
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str = Field(min_length=1)


class OllamaUsageMetrics(BaseModel):
    prompt_eval_count: int | None = None
    eval_count: int | None = None
    total_duration_ns: int | None = None
    response_time_ms: float


class OllamaInferenceResult(BaseModel):
    reply: str
    model: str
    metrics: OllamaUsageMetrics

