import time

from gdo.base.Application import Application
from gdo.base.GDT import GDT
from gdo.core.GDT_String import GDT_String
from gdo.hub.GDO_HubJob import GDO_HubJob
from gdo.hub.HubMethod import HubMethod
from gdo.hub.module_hub import module_hub


class free(HubMethod):
    """hub.free [--actions=a,b] - sink: "bin frei"; get the next job, or nothing (204)."""

    NEEDS_SINK = True

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_String('actions'),
            GDT_String('token'),
        ]

    def hub_execute(self, sink):
        timeout = module_hub.instance().cfg_timeout()
        actions = [a.strip().replace("'", '') for a in str(self.inp('actions') or '').split(',') if a.strip()]
        where = "job_status='queued'"
        if actions:
            where += " AND job_action IN (" + ",".join(f"'{a}'" for a in actions) + ")"
        # Round robin: if another free sink was served less recently, let it go first (alpha: this sink
        # simply takes the oldest queued job; fairness comes from sinks pulling when free).
        db = Application.db()
        db.begin()
        try:
            job = GDO_HubJob.table().select().where(where).order('job_id ASC').first().nocache().exec().fetch_object()
            if not job:
                db.commit()
                return self.respond({}, '204 No Content') if Application.IS_HTTP else self.empty('{}')
            # claim: only if still queued (another sink may have taken it meanwhile)
            claimed = db.query(f"UPDATE gdo_hubjob SET job_status='running', job_sink={int(sink.get_id())}, "
                               f"job_started={time.time()} WHERE job_id={int(job.get_id())} AND job_status='queued'")
            db.commit()
        except Exception:
            db.rollback()
            raise
        job = GDO_HubJob.table().get_by_id(job.get_id())
        if job.gdo_val('job_status') != 'running' or job.gdo_val('job_sink') != str(sink.get_id()):
            return self.respond({}, '204 No Content') if Application.IS_HTTP else self.empty('{}')
        return self.respond({'job': int(job.get_id()), 'request_id': job.gdo_val('job_request'), 'action': job.gdo_val('job_action'), 'args': job.args(), 'timeout': timeout})
