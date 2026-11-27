"""UID-APIKEY check. Token = <uid>-<random>; the user config hub_api_key holds sha256(random)."""
import hashlib
import hmac
import secrets

from gdo.base.Application import Application
from gdo.core.GDO_User import GDO_User


def hash_key(random_part: str) -> str:
    return hashlib.sha256(random_part.encode()).hexdigest()


def new_token(user: GDO_User) -> str:
    random_part = secrets.token_urlsafe(32).replace('-', '_')
    user.save_setting('hub_api_key', hash_key(random_part))
    return f"{user.get_id()}-{random_part}"


def token_from_request(param_token: str | None = None) -> str | None:
    environ = Application.storage('environ', None) or {}
    auth = environ.get('HTTP_AUTHORIZATION', '') if isinstance(environ, dict) else ''
    if auth.lower().startswith('bearer '):
        return auth[7:].strip()
    return (param_token or '').strip() or None


def user_for_token(token: str | None) -> GDO_User | None:
    if not token or '-' not in token:
        return None
    uid, random_part = token.split('-', 1)
    if not uid.isdigit() or not random_part:
        return None
    user = GDO_User.table().get_by_id(uid)
    if not user:
        return None
    stored = user.get_setting_val('hub_api_key') or ''
    if not stored or not hmac.compare_digest(stored, hash_key(random_part)):
        return None
    return user
