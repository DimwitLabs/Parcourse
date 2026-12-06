import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from database import get_session
from dependencies import get_current_user, require_admin
from models.course_cache import CachedCourse
from models.knowledge_graph import CourseKnowledgeNode, KnowledgeEdge, KnowledgeNode
from models.user import User
from schemas.course import CourseResponse
from schemas.knowledge_graph import (
    CourseRef,
    EdgeOut,
    ForgottenNodes,
    KnowledgeGraphResponse,
    NodeOut,
    TidyApply,
    TidyProposal,
    TidyReply,
)
from services.connection import NoConnectionError, failure_detail, resolve
from services.knowledge_graph import apply_tidy, falling, propose_tidy

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/knowledge-graph", tags=["knowledge-graph"])


def _build_graph(session: Session, user_id: uuid.UUID, with_courses: bool = True) -> KnowledgeGraphResponse:
    nodes = session.exec(select(KnowledgeNode).where(KnowledgeNode.user_id == user_id)).all()
    if not nodes:
        return KnowledgeGraphResponse(nodes=[], edges=[])

    node_ids = [n.id for n in nodes]
    edges = session.exec(
        select(KnowledgeEdge).where(
            KnowledgeEdge.source_id.in_(node_ids), KnowledgeEdge.target_id.in_(node_ids)
        )
    ).all()

    node_courses: dict[uuid.UUID, list[CourseRef]] = {n.id: [] for n in nodes}

    if with_courses:
        links = session.exec(
            select(CourseKnowledgeNode)
            .join(CachedCourse, CachedCourse.id == CourseKnowledgeNode.course_id)
            .where(CourseKnowledgeNode.node_id.in_(node_ids), CachedCourse.user_id == user_id)
        ).all()
        course_ids = list({lnk.course_id for lnk in links})
        courses = session.exec(select(CachedCourse).where(CachedCourse.id.in_(course_ids))).all()
        course_title: dict[uuid.UUID, str] = {}
        for c in courses:
            try:
                course = CourseResponse.model_validate_json(c.course_json)
            except Exception:
                course_title[c.id] = "Untitled"
                continue
            # A course is known by its video, the same as everywhere else. Its
            # opening section stands in only where the video went unnamed.
            course_title[c.id] = (
                course.video_title.strip()
                or (course.sections[0].title if course.sections else "")
                or "Untitled"
            )
        for lnk in links:
            if lnk.node_id in node_courses and lnk.course_id in course_title:
                node_courses[lnk.node_id].append(
                    CourseRef(id=str(lnk.course_id), title=course_title[lnk.course_id])
                )

    return KnowledgeGraphResponse(
        nodes=[
            NodeOut(
                id=str(n.id),
                tier=n.tier,
                label=n.label,
                description=n.description,
                mastery_score=n.mastery_score,
                courses=node_courses.get(n.id, []),
            )
            for n in nodes
        ],
        edges=[
            EdgeOut(source_id=str(e.source_id), target_id=str(e.target_id), edge_type=e.edge_type)
            for e in edges
        ],
    )


@router.get("", response_model=KnowledgeGraphResponse)
def get_my_knowledge_graph(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> KnowledgeGraphResponse:
    return _build_graph(session, user.id)


@router.get("/users/{user_id}", response_model=KnowledgeGraphResponse)
def get_user_knowledge_graph(
    user_id: uuid.UUID,
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
) -> KnowledgeGraphResponse:
    target = session.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return _build_graph(session, target.id, with_courses=False)


@router.delete("/nodes/{node_id}", response_model=ForgottenNodes)
def forget_node(
    node_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> ForgottenNodes:
    by_node = {n.id: n for n in session.exec(select(KnowledgeNode).where(KnowledgeNode.user_id == user.id)).all()}
    if node_id not in by_node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Concept not found")

    going = falling(session, node_id, set(by_node))
    for lost in going:
        session.delete(by_node[lost])
    session.commit()
    return ForgottenNodes(forgotten=[str(lost) for lost in going])


@router.post("/tidy", response_model=TidyProposal)
def propose_graph_tidy(
    body: TidyReply,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TidyProposal:
    try:
        connection = resolve(session, user)
    except NoConnectionError as exc:
        raise HTTPException(status_code=status.HTTP_412_PRECONDITION_FAILED, detail=str(exc)) from exc
    try:
        return propose_tidy(
            session, user.id, connection.credentials, connection.model, body.feedback, body.previous, body.declined
        )
    except Exception as exc:
        logger.error("[knowledge_graph]: tidy failed for user %s: %s", user.id, exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=failure_detail(connection, exc)
        ) from exc


@router.post("/tidy/apply", response_model=KnowledgeGraphResponse)
def apply_graph_tidy(
    body: TidyApply,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> KnowledgeGraphResponse:
    apply_tidy(session, user.id, body.changes)
    return _build_graph(session, user.id)
