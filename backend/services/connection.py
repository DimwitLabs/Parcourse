"""An AI connection: which provider, which model, and the credentials for it,
stored as one encrypted JSON blob per row."""
import json
import logging
from dataclasses import dataclass

from sqlmodel import Session

from config import AI_API_BASE, AI_API_KEY, AI_MODEL, AI_PROVIDER
from models.instance_config import INSTANCE_ID, InstanceConfig
from models.user import User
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
        return shared

    logger.error("[connection]: none configured for user %s", user.id)
    raise NoConnectionError("No AI provider configured. Add one in Settings.")


def failure_detail(connection: Connection, exc: Exception) -> str:
    """A provided connection's provider and model stay the operator's business,
    and the provider's own error names both."""
    if isinstance(exc, Busy):
        return str(exc)
    if connection.provided:
        return "The AI that comes with this instance didn't answer. Try again in a minute."
    return f"AI provider request failed: {exc}"
