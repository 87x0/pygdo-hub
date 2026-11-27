from gdo.hub.HubAuth import new_token
from gdo.base.Method import Method


class change_token(Method):
    """hub.change_token - new UID-APIKEY for me, shown once; the old one stops working."""

    def gdo_user_type(self) -> str | None:
        return 'member'

    def gdo_execute(self):
        token = new_token(self._env_user)
        return self.empty(f"Your new hub key (copy it now, it is shown only once): {token}")
