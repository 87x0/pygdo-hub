"""Base for the hub's JSON endpoints. Works on the web (JSON response) and in Dog/CLI (JSON text)."""
import json

from gdo.base.Application import Application
from gdo.base.GDT_RawResponse import GDT_RawResponse
from gdo.base.Method import Method
from gdo.hub.HubAuth import token_from_request, user_for_token


class HubMethod(Method):

    NEEDS_SINK = False

    def gdo_method_hidden(self) -> bool:
        return True

    def json_body(self) -> dict:
        """Raw JSON body if the core keeps it (Application.STORAGE.post_body, requested from gizmore), else {}."""
        raw = Application.storage('post_body', None)
        if raw:
            try:
                data = json.loads(raw if isinstance(raw, str) else raw.decode())
                return data if isinstance(data, dict) else {}
            except ValueError:
                return {}
        return {}

    def inp(self, key: str):
        body = self.json_body()
        if key in body:
            return body[key]
        return self.param_val(key, False)

    def respond(self, data: dict, status: str = '200 OK'):
        if Application.IS_HTTP:
            return GDT_RawResponse.json(data, status=status)
        return self.empty(json.dumps(data, ensure_ascii=False))

    def fail(self, status: str, error: str):
        return self.respond({'error': error}, status)

    def hub_user(self):
        """The caller: Bearer token (web) or token param; in Dog/CLI the logged-in user."""
        token = token_from_request(self.param_val('token', False))
        if token:
            return user_for_token(token)
        return None if Application.IS_HTTP else self._env_user

    def gdo_execute(self):
        user = self.hub_user()
        if user is None:
            return self.fail('401 Unauthorized', 'unauthorized')
        if self.NEEDS_SINK and not user.has_permission('sink'):
            return self.fail('403 Forbidden', 'not_a_sink')
        return self.hub_execute(user)

    def hub_execute(self, user):
        raise NotImplementedError
