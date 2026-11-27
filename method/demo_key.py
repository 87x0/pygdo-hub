from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.core.GDO_Permission import GDO_Permission
from gdo.core.GDO_Server import GDO_Server
from gdo.core.GDO_UserPermission import GDO_UserPermission
from gdo.core.GDT_Name import GDT_Name
from gdo.hub.HubAuth import new_token
from gdo.hub.module_hub import module_hub


class demo_key(Method):
    """hub.demo_key <name> - admin, alpha helper: create/get web user <name>, make it a sink, print a NEW key (old one revoked)."""

    def gdo_user_permission(self) -> str | None:
        return 'admin'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_Name('name').not_null().positional()]

    async def gdo_execute(self):
        server = GDO_Server.get_by_connector('web') if hasattr(GDO_Server, 'get_by_connector') else None
        if server is None:
            server = self._env_user.get_server()
        user = await server.get_or_create_user(self.param_val('name'))
        GDO_Permission.get_or_create(module_hub.SINK_PERMISSION)
        await GDO_UserPermission.grant(user, module_hub.SINK_PERMISSION)
        return self.empty(f"{user.get_name()}{{{server.get_name()}}} key: {new_token(user)}")
