import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class MCQAnswer(BaseModel):
    question_id: str = Field(max_length=100)
    selected_label: str = Field(max_length=100)


class TheoryAnswer(BaseModel):
    question_id: str = Field(max_length=100)
    answer_text: str = Field(max_length=20_000)


class QuizSubmitRequest(BaseModel):
    course_id: str = Field(max_length=100)
    mcq_answers: list[MCQAnswer] = Field(max_length=1_000)
    theory_answers: list[TheoryAnswer] = Field(max_length=1_000)


class TheoryScoreBreakdown(BaseModel):
    accuracy: int
    completeness: int
    relevance: int
    feedback: str


class QuestionResult(BaseModel):
    question_id: str
    question_type: Literal["mcq", "theory"]
    is_correct: bool | None = None
    score: float
    max_score: float
    feedback: str
    breakdown: TheoryScoreBreakdown | None = None


class QuizAttemptSummary(BaseModel):
    """One row of the history: enough to compare attempts, without the weight of
    every question and its feedback."""

    id: uuid.UUID
    total_score: float
    max_score: float
    percentage: float
    created_at: datetime


class QuizResultResponse(BaseModel):
    course_id: str
    total_score: float
    max_score: float
    percentage: float
    results: list[QuestionResult]
    prose_analysis: str = ""
