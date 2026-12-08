from pydantic import BaseModel, Field


class GuardrailRequest(BaseModel):
    transcript: str = Field(max_length=5_000_000)


class GuardrailResult(BaseModel):
    is_learnable: bool
    reason: str
    fun_messages: list[str] = []
