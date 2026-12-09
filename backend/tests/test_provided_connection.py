"""A connection the server provides from its environment.

It is checked at startup, so every half-set shape has to refuse there, and it
never names its provider or model to the people using it."""
import os
import unittest
from dataclasses import replace
from unittest import mock

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("ENCRYPTION_KEY", "Ml4v57Co5JT1bqiqQ5ybWBg5Iq1eRVCDhKTxF4ITsIE=")

import litellm  # noqa: E402

from models.instance_config import InstanceConfig, InstanceMode  # noqa: E402
from models.user import User, UserRole  # noqa: E402
from services import connection as connections  # noqa: E402
from services.connection import Connection, failure, from_environment, serialize  # noqa: E402

NONE_SET = {"api_key": "", "api_base": ""}


def _session(default_connection=None):
    session = mock.Mock()
    session.get.return_value = InstanceConfig(mode=InstanceMode.multi, default_connection=default_connection)
    return session


def _user(connection=None):
    return User(email="ada@example.com", role=UserRole.student, connection=connection)


class FromEnvironmentTests(unittest.TestCase):
    def test_nothing_set_provides_nothing(self):
        self.assertIsNone(from_environment("", "", NONE_SET))

    def test_a_key_provider_needs_its_key(self):
        provided = from_environment("openrouter", "openai/gpt-4o-mini", {**NONE_SET, "api_key": "sk-or-1"})
        self.assertEqual(provided, Connection("openrouter", "openrouter/openai/gpt-4o-mini", {"api_key": "sk-or-1"}, True))
        with self.assertRaisesRegex(ValueError, "AI_API_KEY"):
            from_environment("openrouter", "openai/gpt-4o-mini", NONE_SET)

    def test_a_local_server_falls_back_to_its_usual_address(self):
        provided = from_environment("ollama", "llama3.1", NONE_SET)
        self.assertEqual(provided.credentials, {"api_base": "http://localhost:11434"})

    def test_provider_and_model_come_together(self):
        with self.assertRaisesRegex(ValueError, "together"):
            from_environment("openrouter", "", {**NONE_SET, "api_key": "k"})
        with self.assertRaisesRegex(ValueError, "together"):
            from_environment("", "gpt-4o-mini", NONE_SET)
        with self.assertRaisesRegex(ValueError, "together"):
            from_environment("", "", {**NONE_SET, "api_key": "k"})

    def test_an_unknown_provider_refuses(self):
        with self.assertRaisesRegex(ValueError, "AI_PROVIDER"):
            from_environment("not-a-provider", "x", {**NONE_SET, "api_key": "k"})

    def test_a_setting_the_provider_ignores_refuses(self):
        with self.assertRaisesRegex(ValueError, "AI_API_BASE"):
            from_environment("openrouter", "x", {"api_key": "k", "api_base": "http://example.com"})

    def test_a_provider_with_fields_the_environment_cannot_carry_refuses(self):
        with self.assertRaisesRegex(ValueError, "only Settings"):
            from_environment("bedrock", "anthropic.claude", {**NONE_SET, "api_key": "k"})


PROVIDED = Connection("openrouter", "openrouter/openai/gpt-4o-mini", {"api_key": "sk-or-1"}, True)


class ResolveTests(unittest.TestCase):
    def test_a_provided_connection_beats_the_instance_default(self):
        default = serialize("openai", "gpt-4o", {"api_key": "sk-default"})
        with mock.patch.object(connections, "PROVIDED", PROVIDED):
            self.assertIs(connections.resolve(_session(default), _user()), PROVIDED)

    def test_a_users_own_key_still_wins(self):
        own = serialize("anthropic", "claude-sonnet-4", {"api_key": "sk-ant-own"})
        with mock.patch.object(connections, "PROVIDED", PROVIDED):
            self.assertEqual(connections.resolve(_session(), _user(own)).credentials, {"api_key": "sk-ant-own"})

    def test_without_one_the_instance_default_is_used(self):
        default = serialize("openai", "gpt-4o", {"api_key": "sk-default"})
        with mock.patch.object(connections, "PROVIDED", None):
            self.assertEqual(connections.resolve(_session(default), _user()).model, "openai/gpt-4o")


class FailureTests(unittest.TestCase):
    OWN = Connection("openai", "openai/gpt-4o", {"api_key": "k"})
    REJECTED = litellm.AuthenticationError("Incorrect API key provided: sk-ab***yz", "openai", "gpt-4o")

    def test_a_provided_connection_never_names_its_provider_or_model(self):
        _, detail = failure(PROVIDED, RuntimeError("openrouter/openai/gpt-4o-mini: key limit reached"))
        self.assertNotIn("gpt", detail)
        self.assertNotIn("openrouter", detail)

    def test_the_providers_own_words_never_reach_the_person(self):
        for exc in (self.REJECTED, RuntimeError("OpenAIException sk-ab***yz quota exceeded")):
            _, detail = failure(self.OWN, exc)
            self.assertNotIn("sk-", detail)
            self.assertNotIn("OpenAI", detail)

    def test_a_rejected_key_points_at_settings(self):
        self.assertEqual(failure(self.OWN, self.REJECTED), (412, "The AI key was rejected. Check it in Settings."))

    def test_a_rejected_shared_key_sends_a_member_to_their_admin(self):
        status, detail = failure(replace(self.OWN, editable=False), self.REJECTED)
        self.assertEqual(status, 412)
        self.assertIn("Ask your admin", detail)

    def test_a_rate_limit_is_not_something_settings_can_fix(self):
        limited = litellm.RateLimitError("slow down", "openai", "gpt-4o")
        self.assertEqual(failure(self.OWN, limited), (502, "The provider is rate limiting this key. Try again shortly."))

    def test_only_an_admin_can_edit_the_shared_key(self):
        default = serialize("openai", "gpt-4o", {"api_key": "sk-default"})
        with mock.patch.object(connections, "PROVIDED", None):
            self.assertFalse(connections.resolve(_session(default), _user()).editable)


class SettingsTests(unittest.TestCase):
    def test_the_instance_connection_cannot_be_set_or_cleared(self):
        from fastapi import HTTPException

        from routers import settings
        from schemas.settings import ConnectionUpdateRequest

        body = ConnectionUpdateRequest(provider="openai", model="gpt-4o", credentials={"api_key": "k"})
        admin = User(email="ada@example.com", role=UserRole.admin)
        with mock.patch.object(settings, "PROVIDED", PROVIDED):
            for call in (
                lambda: settings.set_instance_connection(body, admin, _session()),
                lambda: settings.clear_instance_connection(admin, _session()),
            ):
                with self.assertRaises(HTTPException) as raised:
                    call()
                self.assertEqual(raised.exception.status_code, 409)

    def test_an_admin_tests_their_own_saved_key(self):
        from routers import settings
        from schemas.settings import ConnectionUpdateRequest

        default = serialize("openai", "gpt-4o", {"api_key": "sk-default"})
        own = serialize("openai", "gpt-4o", {"api_key": "sk-own"})
        admin = User(email="ada@example.com", role=UserRole.admin, connection=own)
        body = ConnectionUpdateRequest(provider="openai", model="gpt-4o", credentials={})
        with mock.patch.object(settings, "PROVIDED", PROVIDED):
            self.assertEqual(settings._credentials_for_test(body, admin, _session(default)), {"api_key": "sk-own"})
        with mock.patch.object(settings, "PROVIDED", None):
            self.assertEqual(settings._credentials_for_test(body, admin, _session(default)), {"api_key": "sk-default"})


if __name__ == "__main__":
    unittest.main()
