"""An AI connection: which provider, which model, and the credentials for it,
stored as one encrypted JSON blob per row."""
import json
import logging
from dataclasses import dataclass, replace

import litellm
from sqlmodel import Session

from config import AI_API_BASE, AI_API_KEY, AI_MODEL, AI_PROVIDER
from models.instance_config import INSTANCE_ID, InstanceConfig
from models.user import User, UserRole
from services.crypto import decrypt, encrypt
from services.llm import Busy
from services.providers import get, qualify

logger = logging.getLogger(__name__)


class NoConnectionError(Exception):
    pass


@dataclass(frozen=True)
class Connection:
    provider: str
    model: str
    credentials: dict[str, str]
    provided: bool = False
    # False for the instance's shared key in the hands of someone who is not an admin.
    editable: bool = True

    @property
    def has_credentials(self) -> bool:
        return any(v.strip() for v in self.credentials.values())


def serialize(provider: str, model: str, credentials: dict[str, str]) -> str:
    allowed = {f.name for f in get(provider).fields}
    unknown = set(credentials) - allowed
    if unknown:
        raise ValueError(f"Unknown fields for {provider}: {', '.join(sorted(unknown))}")
    payload = {
        "provider": provider,
        "model": qualify(provider, model),
        "credentials": {k: v for k, v in credentials.items() if v.strip()},
    }
    return encrypt(json.dumps(payload))


def deserialize(blob: str | None) -> Connection | None:
    if not blob:
        return None
    try:
        payload = json.loads(decrypt(blob))
        return Connection(
            provider=payload["provider"],
            model=payload["model"],
            credentials=payload.get("credentials") or {},
        )
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        logger.error("[connection]: stored connection is unreadable: %s", exc)
        raise ValueError("Stored connection is unreadable. Save the connection again.") from exc


def from_environment(provider_key: str, model: str, values: dict[str, str]) -> Connection | None:
    """None when nothing is set. Raises ValueError naming the variable at
    fault, and runs at import, so a half-set one stops startup instead of
    surfacing when someone first builds a course."""
    if not provider_key and not model and not any(values.values()):
        return None
    if not provider_key or not model:
        raise ValueError("AI_PROVIDER and AI_MODEL are set together, or not at all")
    try:
        provider = get(provider_key)
    except KeyError as exc:
        raise ValueError(f"AI_PROVIDER is not a provider Parcourse knows: {provider_key!r}") from exc

    carried = [f for f in provider.fields if f.name not in values]
    if carried:
        raise ValueError(f"{provider.label} needs a {carried[0].label}, which only Settings can hold")
    names = {f.name for f in provider.fields}
    stray = [name for name, value in values.items() if value and name not in names]
    if stray:
        raise ValueError(f"{provider.label} doesn't use {', '.join(f'AI_{n.upper()}' for n in stray)}")

    credentials: dict[str, str] = {}
    for field in provider.fields:
        value = values[field.name] or field.default
        if value:
            credentials[field.name] = value
        elif not field.skip_label:
            raise ValueError(f"AI_{field.name.upper()} is needed for {provider.label}")
    return Connection(provider.key, qualify(provider.key, model), credentials, provided=True)


PROVIDED = from_environment(AI_PROVIDER, AI_MODEL, {"api_key": AI_API_KEY, "api_base": AI_API_BASE})


def resolve(session: Session, user: User) -> Connection:
    own = deserialize(user.connection)
    if own and own.has_credentials:
        logger.info("[connection]: using user connection, provider=%s model=%s", own.provider, own.model)
        return own

    if PROVIDED is not None:
        logger.info("[connection]: using the provided connection")
        return PROVIDED

    instance = session.get(InstanceConfig, INSTANCE_ID)
    shared = deserialize(instance.default_connection if instance else None)
    if shared and shared.has_credentials:
        logger.info("[connection]: using instance connection, provider=%s model=%s", shared.provider, shared.model)
        return replace(shared, editable=user.role == UserRole.admin)

    logger.error("[connection]: none configured for user %s", user.id)
    raise NoConnectionError("No AI provider configured. Add one in Settings.")


# Ordered: the first matching class wins, so narrower errors come first.
_ERROR_MESSAGES: tuple[tuple[type[Exception], str], ...] = (
    (litellm.AuthenticationError, "Those credentials were rejected. Check the key and try again."),
    (litellm.NotFoundError, "{model} is not a model this provider offers. Check the model ID."),
    (litellm.RateLimitError, "The provider is rate limiting this key. Try again shortly."),
    (litellm.Timeout, "Could not reach the provider. Check the server URL and that it is running."),
    (litellm.APIConnectionError, "Could not reach the provider. Check the server URL and that it is running."),
    (litellm.ServiceUnavailableError, "The provider is unavailable right now. Try again shortly."),
    (litellm.BadRequestError, "The provider rejected the request for {model}."),
)


def readable_error(exc: Exception, model: str) -> str | None:
    for kind, message in _ERROR_MESSAGES:
        if isinstance(exc, kind):
            return message.format(model=model)
    return None


def failure(connection: Connection, exc: Exception) -> tuple[int, str]:
    """The status and message for a failed AI call. The provider's own error names the
    provider, the model and part of the key, so it goes to the log and never to the person.
    412 is what the frontend reads as fixable in Settings."""
    if isinstance(exc, Busy):
        return 502, str(exc)
    if connection.provided:
        return 502, "The AI that comes with this instance didn't answer. Try again in a minute."
    if isinstance(exc, litellm.AuthenticationError):
        if connection.editable:
            return 412, "The AI key was rejected. Check it in Settings."
        return 412, "This instance's AI key was rejected. Ask your admin to check it, or add your own in Settings."
    return 502, readable_error(exc, connection.model) or "The AI provider didn't answer. Try again in a minute."
