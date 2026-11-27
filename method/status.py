from gdo.base.GDT import GDT
from gdo.core.GDT_String import GDT_String
from gdo.hub.GDO_HubJob import GDO_HubJob
from gdo.hub.HubMethod import HubMethod
from gdo.hub.module_hub import module_hub


class status(HubMethod):
    """hub.status <request_id> - client: status and result of my job."""

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_String('request_id').maxlen(64).positional(),
            GDT_String('token'),
        ]

    def hub_execute(self, user):
        rid = str(self.inp('request_id') or '')
        job = GDO_HubJob.for_request(user.get_id(), rid) if rid else None
        if not job:
            return self.fail('404 Not Found', 'not_found')
        job.expire_if_overdue(module_hub.instance().cfg_timeout())
        return self.respond(job.to_status())
