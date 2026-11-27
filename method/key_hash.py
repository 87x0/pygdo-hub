import re

from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.core.GDO_Permission import GDO_Permission
from gdo.core.GDO_Server import GDO_Server
from gdo.core.GDO_UserPermission import GDO_UserPermission
from gdo.core.GDT_Name import GDT_Name
from gdo.core.GDT_String import GDT_String
from gdo.hub.module_hub import module_hub


class key_hash(Method):
    """hub.key_hash <name> <sha256> - admin: web user <name> becomes a sink whose key is <uid>-<secret>, where
    sha256(secret) = <sha256>. The owner keeps the secret; only the hash ever travels. Prints the uid."""

    def gdo_user_permission(self) -> str | None:
        return 'admin'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_Name('name').not_null().positional(), GDT_String('sha256').not_null().positional()]

    async def gdo_execute(self):
        digest = (self.param_val('sha256') or '').lower()
        if not re.fullmatch(r'[0-9a-f]{64}', digest):
            return self.empty('sha256 must be 64 hex characters.')
        server = self._env_user.get_server()
        user = await server.get_or_create_user(self.param_val('name'))
        GDO_Permission.get_or_create(module_hub.SINK_PERMISSION)
        await GDO_UserPermission.grant(user, module_hub.SINK_PERMISSION)
        user.save_setting('hub_api_key', digest)
        return self.empty(f"{user.get_name()} is a sink. Its key is {user.get_id()}-<your secret>.")
