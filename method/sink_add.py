from gdo.base.GDT import GDT
from gdo.base.Method import Method
from gdo.core.GDO_Permission import GDO_Permission
from gdo.core.GDO_UserPermission import GDO_UserPermission
from gdo.core.GDT_User import GDT_User
from gdo.hub.module_hub import module_hub


class sink_add(Method):
    """hub.sink_add <user> - admin: give a hub user the sink permission (its UID-APIKEY then works for free/done)."""

    def gdo_user_permission(self) -> str | None:
        return 'admin'

    def gdo_parameters(self) -> list[GDT]:
        return [GDT_User('user').not_null().positional()]

    async def gdo_execute(self):
        user = self.param_value('user')
        GDO_Permission.get_or_create(module_hub.SINK_PERMISSION)
        await GDO_UserPermission.grant(user, module_hub.SINK_PERMISSION)
        return self.empty(f"{user.get_displayname()} is now a hub sink.")
