import logging
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context

import litellm

from schemas.course import CourseResponse
from schemas.quiz import MCQAnswer, QuestionResult, QuizResultResponse, TheoryAnswer, TheoryScoreBreakdown
from services.llm import ai_slot, complete_json
from services.prompts import load
from services.providers import for_call

logger = logging.getLogger(__name__)

_DIMENSIONS = [
    ("accuracy", "is what the student wrote factually correct? 5 = everything stated is correct, "
     "0 = what's stated is false or nonsensical."),
    ("completeness", "how much of the reference answer's key ideas are covered? 5 = all key ideas "
     "are covered, 0 = none of them are present."),
    ("relevance", "does the answer actually address the question asked? 5 = fully on-topic, "
     "0 = does not address the question at all."),
]

_DIMENSIONS_TEXT = "\n".join(f"- {name}: {description}" for name, description in _DIMENSIONS)

_THEORY_GRADE_PROMPT = load("quiz_theory_grade")


def _grade_theory(
    question: str, reference_answer: str, student_answer: str, credentials: dict[str, str], model: str
) -> TheoryScoreBreakdown:
    logger.info("[quiz]: grading theory answer, model=%s", model)
    prompt = _THEORY_GRADE_PROMPT.format(
        question=question,
        reference_answer=reference_answer,
        student_answer=student_answer,
        dimensions=_DIMENSIONS_TEXT,
    )
    data = complete_json(
        model=model,
        credentials=credentials,
        prompt=prompt,
        schema=TheoryScoreBreakdown,
        temperature=0,
    )
    if "feedback" in data:
        data["feedback"] = data["feedback"].replace("—", ",").replace("–", ",")
    return TheoryScoreBreakdown(**data)


_PROSE_ANALYSIS_PROMPT = load("quiz_prose_analysis")


def _generate_prose_analysis(
    section_titles: list[str],
    results_summary: str,
    answered_count: int,
    total_count: int,
    credentials: dict[str, str],
    model: str,
) -> str:
    logger.info("[quiz]: generating prose analysis, model=%s", model)
    prompt = _PROSE_ANALYSIS_PROMPT.format(
        section_titles="\n".join(f"- {t}" for t in section_titles),
        results_summary=results_summary,
        answered_count=answered_count,
        total_count=total_count,
    )
    try:
        with ai_slot():
            response = litellm.completion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                **for_call(model, credentials),
            )
        text = response.choices[0].message.content.strip().strip('"')
        return text.replace("—", ",").replace("–", ",")
    except Exception as exc:
        logger.warning("[quiz]: prose analysis generation failed: %s", exc)
        return ""


def score_submission(
    course_id: str,
    course: CourseResponse,
    mcq_answers: list[MCQAnswer],
    theory_answers: list[TheoryAnswer],
    credentials: dict[str, str],
    model: str,
) -> QuizResultResponse:
    logger.info("[quiz]: scoring submission for course %s (%d MCQs, %d theory answers)", course_id, len(mcq_answers), len(theory_answers))
    mcq_answer_lookup = {a.question_id: a for a in mcq_answers}
    theory_answer_lookup = {a.question_id: a for a in theory_answers}

    results: list[QuestionResult] = []

    answered = [
        (q, theory_answer_lookup[q.id].answer_text)
        for section in course.sections
        for q in section.theory_questions
        if q.id in theory_answer_lookup and theory_answer_lookup[q.id].answer_text.strip()
    ]
    def grade(question, text):
        return question.id, _grade_theory(question.question, question.reference_answer, text, credentials, model)

    # One call per answer; in a row, a long quiz outlasts the proxy in front of it.
    # The submission takes one slot for all of them, or a few students would fill every slot.
    with ai_slot(), ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [pool.submit(copy_context().run, grade, *job) for job in answered]
        breakdowns = dict(job.result() for job in jobs)

    for section in course.sections:
        for question in section.mcqs:
            answer = mcq_answer_lookup.get(question.id)
            if answer is None:
                results.append(QuestionResult(
                    question_id=question.id, question_type="mcq",
                    is_correct=False, score=0.0, max_score=1.0,
                    feedback="Question was skipped.",
                ))
                continue
            is_correct = answer.selected_label == question.correct_label
            results.append(QuestionResult(
                question_id=question.id, question_type="mcq",
                is_correct=is_correct,
                score=1.0 if is_correct else 0.0, max_score=1.0,
                feedback=question.explanation,
            ))

        for question in section.theory_questions:
            breakdown = breakdowns.get(question.id)
            if breakdown is None:
                results.append(QuestionResult(
                    question_id=question.id, question_type="theory",
                    is_correct=None, score=0.0, max_score=5.0,
                    feedback="Question was skipped.",
                ))
                continue
            average = round((breakdown.accuracy + breakdown.completeness + breakdown.relevance) / 3, 1)
            results.append(QuestionResult(
                question_id=question.id, question_type="theory",
                is_correct=None, score=average, max_score=5.0,
                feedback=breakdown.feedback, breakdown=breakdown,
            ))

    total_score = sum(r.score for r in results)
    max_score = sum(r.max_score for r in results)
    percentage = round((total_score / max_score * 100), 1) if max_score else 0.0

    question_lookup: dict[str, str] = {}
    for section in course.sections:
        for q in section.mcqs:
            question_lookup[q.id] = q.question
        for q in section.theory_questions:
            question_lookup[q.id] = q.question

    summary_lines = []
    for r in results:
        q_text = question_lookup.get(r.question_id, "Unknown question")
        skipped = r.feedback == "Question was skipped."
        if r.question_type == "mcq":
            status = "skipped" if skipped else ("correct" if r.is_correct else "incorrect")
        else:
            status = "skipped" if skipped else f"scored {r.score:.1f}/5"
        summary_lines.append(f"- [{status}] {q_text}")

    section_titles = [s.title for s in course.sections]
    answered_count = sum(1 for r in results if r.feedback != "Question was skipped.")
    if answered_count == 0:
        prose_analysis = ""
    else:
        prose_analysis = _generate_prose_analysis(section_titles, "\n".join(summary_lines), answered_count, len(results), credentials, model)

    logger.info("[quiz]: scoring complete for course %s — %.1f/%.1f (%.1f%%)", course_id, total_score, max_score, percentage)
    return QuizResultResponse(
        course_id=course_id,
        total_score=total_score,
        max_score=max_score,
        percentage=percentage,
        results=results,
        prose_analysis=prose_analysis,
    )
