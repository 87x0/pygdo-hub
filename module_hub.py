from __future__ import annotations

from gdo.base.GDO import GDO
from gdo.base.GDO_Module import GDO_Module
from gdo.base.GDT import GDT
from gdo.core.GDT_Int import GDT_Int
from gdo.core.GDT_Secret import GDT_Secret


class module_hub(GDO_Module):
    """pygdo-hub: central job hub for mira-connect clients and pygdo-sink workers. See README.md."""

    SINK_PERMISSION = 'sink'

    def gdo_dependencies(self) -> list:
        return ['date', 'user', 'sink']

    def gdo_classes(self) -> list[type[GDO]]:
        from gdo.hub.GDO_HubJob import GDO_HubJob
        return [GDO_HubJob]

    async def gdo_install(self):
        from gdo.core.GDO_Permission import GDO_Permission
        from gdo.sink.module_sink import module_sink
        GDO_Permission.get_or_create(self.SINK_PERMISSION)
        await module_sink.ensure_mc_identity()

    def gdo_module_config(self) -> list[GDT]:
        return [
            GDT_Int('hub_credits_per_minute').min(0).initial('60'),
            GDT_Int('hub_timeout').min(10).initial('300'),  # seconds
        ]

    def gdo_user_config(self) -> list[GDT]:
        return [
            GDT_Secret('hub_api_key'),  # sha256 hex of the random key part, never the key itself
        ]

    def cfg_credits_per_minute(self) -> int:
        return int(self.get_config_val('hub_credits_per_minute') or 60)

    def cfg_timeout(self) -> int:
        return int(self.get_config_val('hub_timeout') or 300)
