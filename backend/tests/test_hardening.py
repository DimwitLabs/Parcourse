"""What a signed-in person, or somebody guessing at being one, is kept from."""

import os
import unittest
from contextvars import Context
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("ENCRYPTION_KEY", "Ml4v57Co5JT1bqiqQ5ybWBg5Iq1eRVCDhKTxF4ITsIE=")

from fastapi import HTTPException  # noqa: E402
from fastapi.security import HTTPAuthorizationCredentials  # noqa: E402
from pydantic import ValidationError  # noqa: E402

import dependencies  # noqa: E402
from models.user import User, UserRole  # noqa: E402
from routers import auth as auth_router  # noqa: E402
from routers import course as course_router  # noqa: E402
from routers import settings as settings_router  # noqa: E402
from schemas.auth import ChangePasswordRequest, LoginRequest  # noqa: E402
from schemas.quiz import TheoryAnswer  # noqa: E402
from schemas.settings import ConnectionUpdateRequest  # noqa: E402
from services import llm  # noqa: E402
from services.auth import create_token, hash_password  # noqa: E402
from tests.test_change_password import a_session  # noqa: E402


def _someone(session, **fields) -> User:
    user = User(email="someone@example.com", hashed_password=hash_password("Password1"), role=UserRole.student, **fields)
    session.add(user)
    session.flush()
    return user


def _acting_as(user: User, session, path: str = "/courses") -> User:
    request = SimpleNamespace(url=SimpleNamespace(path=path))
    bearer = HTTPAuthorizationCredentials(scheme="Bearer", credentials=create_token(user))
    return dependencies.get_current_user(request, bearer, session)


class Tokens(unittest.TestCase):
    def setUp(self):
        self.session = a_session()

    def test_a_new_password_ends_sessions_started_under_the_old_one(self):
        user = _someone(self.session)
        request = SimpleNamespace(url=SimpleNamespace(path="/courses"))
        old = HTTPAuthorizationCredentials(scheme="Bearer", credentials=create_token(user))

        fresh = auth_router.change_password(
            ChangePasswordRequest(password="Password2", current_password="Password1"), user, self.session
        )

        with self.assertRaises(HTTPException) as refused:
            dependencies.get_current_user(request, old, self.session)
        self.assertEqual(refused.exception.status_code, 401)
        new = HTTPAuthorizationCredentials(scheme="Bearer", credentials=fresh.access_token)
        self.assertEqual(dependencies.get_current_user(request, new, self.session).id, user.id)

    def test_a_temporary_password_can_only_be_replaced(self):
        user = _someone(self.session, must_change_password=True)
        with self.assertRaises(HTTPException) as refused:
            _acting_as(user, self.session)
        self.assertEqual(refused.exception.status_code, 403)
        self.assertEqual(_acting_as(user, self.session, "/auth/change-password").id, user.id)


class Guessing(unittest.TestCase):
    def test_ten_wrong_passwords_pause_sign_in_for_that_address(self):
        session = a_session()
        _someone(session)
        auth_router._failed.clear()
        wrong = LoginRequest(email="someone@example.com", password="nope")
        for _ in range(10):
            with self.assertRaises(HTTPException) as refused:
                auth_router.login(wrong, session)
            self.assertEqual(refused.exception.status_code, 401)

        with self.assertRaises(HTTPException) as paused:
            auth_router.login(LoginRequest(email="someone@example.com", password="Password1"), session)
        self.assertEqual(paused.exception.status_code, 429)
        auth_router._failed.clear()


class ServerAddresses(unittest.TestCase):
    def test_only_an_admin_points_the_backend_at_a_server(self):
        student = User(email="s@example.com", role=UserRole.student)
        admin = User(email="a@example.com", role=UserRole.admin)
        with self.assertRaises(HTTPException) as refused:
            settings_router._refuse_a_server_of_their_own("ollama", student)
        self.assertEqual(refused.exception.status_code, 403)
        settings_router._refuse_a_server_of_their_own("ollama", admin)
        settings_router._refuse_a_server_of_their_own("openai", student)

        offered = {p.key for p in settings_router.list_providers(student)}
        self.assertNotIn("ollama", offered)
        self.assertIn("openai", offered)


class Sizes(unittest.TestCase):
    def test_an_answer_has_an_upper_size(self):
        with self.assertRaises(ValidationError):
            TheoryAnswer(question_id="q1", answer_text="x" * 20_001)


class Busy(unittest.TestCase):
    def test_the_thirty_first_model_call_is_turned_away(self):
        with mock.patch.object(llm, "_slots", llm.threading.BoundedSemaphore(1)):
            with llm.ai_slot():
                with llm.ai_slot():
                    pass
                with self.assertRaises(llm.Busy):
                    Context().run(llm.ai_slot().__enter__)
            with llm.ai_slot():
                pass

    def test_a_whole_quiz_is_graded_on_one_slot(self):
        from schemas.quiz import TheoryAnswer as Answer, TheoryScoreBreakdown
        from services import quiz
        from tests.test_cheatsheet import course

        made = course("First")
        made.sections[0].theory_questions = [SimpleNamespace(id=str(i), question="q", reference_answer="a") for i in range(8)]
        answers = [Answer(question_id=str(i), answer_text="x") for i in range(8)]
        graded = TheoryScoreBreakdown(accuracy=5, completeness=5, relevance=5, feedback="")

        def answer(**_):
            with llm.ai_slot():
                return graded.model_dump()

        with mock.patch.object(llm, "_slots", llm.threading.BoundedSemaphore(1)), \
             mock.patch.object(quiz, "complete_json", side_effect=answer) as asked, \
             mock.patch.object(quiz, "_generate_prose_analysis", return_value=""):
            quiz.score_submission("c1", made, [], answers, {}, "m")
        self.assertEqual(asked.call_count, 8)

    def test_the_same_video_is_not_made_twice_at_once(self):
        user = User(email="s@example.com", role=UserRole.student)
        body = SimpleNamespace(video_id="abcdefghijk")
        course_router._being_made.add((user.id, body.video_id))
        try:
            with self.assertRaises(HTTPException) as refused:
                course_router.generate_course(body, None, user, None)
            self.assertEqual(refused.exception.status_code, 409)
        finally:
            course_router._being_made.clear()


class OneBadQuestion(unittest.TestCase):
    def test_a_question_missing_a_part_is_skipped(self):
        from services.course import _mcq, _theory

        self.assertIsNone(_mcq({"question": "q", "options": [{"label": "A", "text": "a"}], "correct_label": "A"}))
        self.assertIsNone(_theory({"question": "q"}))

    def test_an_answer_that_is_not_among_the_options_is_skipped(self):
        from services.course import _mcq

        asked = {"question": "q", "options": [{"label": "A", "text": "a"}], "explanation": "e"}
        self.assertIsNone(_mcq({**asked, "correct_label": "a)"}))
        self.assertEqual(_mcq({**asked, "correct_label": "A"}).correct_label, "A")


class EveryoneRefusedAtOnce(unittest.TestCase):
    def test_they_share_one_reconnect(self):
        import threading
        import time
        from unittest.mock import patch

        from services import vpn

        calls = []

        def reconnect():
            calls.append(1)
            time.sleep(0.05)
            return True

        with patch("services.vpn.VPN_CONTROL_URL", "http://vpn:8000"), patch("services.vpn._reconnect", reconnect):
            threads = [threading.Thread(target=vpn.rotate) for _ in range(5)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
