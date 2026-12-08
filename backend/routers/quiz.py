import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

logger = logging.getLogger(__name__)

from database import get_session
from dependencies import get_current_user
from models.course_cache import CachedCourse
from models.knowledge_graph import CourseKnowledgeNode, KnowledgeNode
from models.quiz_attempt import QuizAttempt
from models.user import User
from schemas.course import CourseResponse
from schemas.quiz import QuizAttemptSummary, QuizResultResponse, QuizSubmitRequest
from services.connection import NoConnectionError, failure_detail, resolve
from services.knowledge_graph import extract_and_merge
from services.quiz import score_submission

router = APIRouter(prefix="/quiz", tags=["quiz"])


@router.post("/score", response_model=QuizResultResponse)
def score_quiz(
    body: QuizSubmitRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> QuizResultResponse:
    logger.info("[quiz]: score requested for course_id=%s by user %s", body.course_id, user.id)
    try:
        course_uuid = uuid.UUID(body.course_id)
    except ValueError as exc:
        logger.warning("[quiz]: invalid course_id=%s", body.course_id)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid course_id") from exc

    cached = session.get(CachedCourse, course_uuid)
    if cached is None or cached.user_id != user.id:
        logger.warning("[quiz]: course not found course_id=%s", body.course_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    course = CourseResponse.model_validate_json(cached.course_json)
    try:
        connection = resolve(session, user)
    except NoConnectionError as exc:
        raise HTTPException(status_code=status.HTTP_412_PRECONDITION_FAILED, detail=str(exc)) from exc
    model = connection.model
    user_id = user.id
    # Hands the connection back for the minutes the model takes.
    session.commit()

    try:
        result = score_submission(body.course_id, course, body.mcq_answers, body.theory_answers, connection.credentials, model)
    except Exception as exc:
        logger.error("[quiz]: AI scoring failed for course_id=%s: %s", body.course_id, exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=failure_detail(connection, exc)
        ) from exc

    logger.info("[quiz]: scored course_id=%s, score=%s/%s (%.1f%%)", body.course_id, result.total_score, result.max_score, result.percentage)
    attempt = QuizAttempt(
        course_id=course_uuid,
        user_id=user_id,
        total_score=result.total_score,
        max_score=result.max_score,
        percentage=result.percentage,
        result_json=result.model_dump_json(),
    )
    session.add(attempt)
    # Saved now, so the score survives whatever the knowledge graph does next.
    session.commit()

    linked = select(CourseKnowledgeNode).where(CourseKnowledgeNode.course_id == course_uuid)
    if session.exec(linked).first() is None:
        # A course with no concepts at all is extracted again on every submission, which is rare enough not to store a mark for.
        try:
            extract_and_merge(session, user_id, course_uuid, course, course.video_id, connection.credentials, model)
        except Exception:
            logger.exception("Knowledge graph extraction failed for course %s", course_uuid)
            session.rollback()

    mastery_score = result.percentage / 100.0
    nodes = session.exec(
        select(KnowledgeNode)
        .join(CourseKnowledgeNode, CourseKnowledgeNode.node_id == KnowledgeNode.id)
        .where(CourseKnowledgeNode.course_id == course_uuid)
    ).all()
    for node in nodes:
        node.mastery_score = max(node.mastery_score, mastery_score)
        node.last_touched_at = datetime.now(timezone.utc)
        session.add(node)

    session.commit()

    return result


@router.get("/attempts/{course_id}", response_model=QuizResultResponse)
def get_latest_attempt(
    course_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> QuizResultResponse:
    logger.info("[quiz]: get latest attempt for course_id=%s by user %s", course_id, user.id)
    attempt = session.exec(
        select(QuizAttempt)
        .where(QuizAttempt.course_id == course_id, QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.created_at.desc())
    ).first()
    if attempt is None:
        logger.warning("[quiz]: no attempt found for course_id=%s", course_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No attempt found")
    return QuizResultResponse.model_validate_json(attempt.result_json)


@router.get("/attempts/{course_id}/history", response_model=list[QuizAttemptSummary])
def list_attempts(
    course_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[QuizAttemptSummary]:
    """Newest first, because the last attempt is the one being looked for."""
    logger.info("[quiz]: listing attempts for course_id=%s by user %s", course_id, user.id)
    attempts = session.exec(
        select(QuizAttempt)
        .where(QuizAttempt.course_id == course_id, QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.created_at.desc())
    ).all()
    return [QuizAttemptSummary.model_validate(a, from_attributes=True) for a in attempts]


@router.get("/attempt/{attempt_id}", response_model=QuizResultResponse)
def get_attempt(
    attempt_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> QuizResultResponse:
    """The owner is part of the lookup rather than a check after it, so somebody
    else's attempt is not found rather than refused."""
    attempt = session.exec(
        select(QuizAttempt).where(QuizAttempt.id == attempt_id, QuizAttempt.user_id == user.id)
    ).first()
    if attempt is None:
        logger.warning("[quiz]: attempt %s not found for user %s", attempt_id, user.id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No attempt found")
    return QuizResultResponse.model_validate_json(attempt.result_json)
