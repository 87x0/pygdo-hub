import json
import math
import time

from gdo.base.GDT import GDT
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_Text import GDT_Text
from gdo.hub.GDO_HubJob import GDO_HubJob
from gdo.hub.HubMethod import HubMethod
from gdo.hub.module_hub import module_hub


class done(HubMethod):
    """hub.done --job= --result={json} - sink: deliver the result. A repeated done returns the same receipt."""

    NEEDS_SINK = True

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_String('job'),
            GDT_Text('result'),
            GDT_String('token'),
        ]

    def receipt(self, job):
        return {'job': int(job.get_id()), **job.to_status()}

    def hub_execute(self, sink):
        job_id = str(self.inp('job') or '')
        job = None
        if job_id.isascii() and job_id.isdecimal():
            job = GDO_HubJob.table().select().where(
                f"job_id={int(job_id)} AND job_sink={int(sink.get_id())}"
            ).first().nocache().exec().fetch_object()
        if not job:
            return self.fail('404 Not Found', 'not_found')
        status = job.gdo_val('job_status')
        if status == 'done':
            return self.respond(self.receipt(job))  # repeat: same receipt, no new charge
        hub = module_hub.instance()
        job.expire_if_overdue(hub.cfg_timeout())
        if job.gdo_val('job_status') != 'running':
            return self.fail('409 Conflict', 'job_not_running')
        result = self.inp('result')
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except ValueError:
                pass  # plain text result is fine
        now = time.time()
        seconds = round(now - job.fnum('job_started'), 3)
        credits = math.ceil((seconds + 2) * hub.cfg_credits_per_minute() / 60)  # whole credits, rounded up
        job.save_vals({
            'job_status': 'done', 'job_finished': str(now), 'job_seconds': str(seconds),
            'job_credits': str(credits), 'job_result': json.dumps(result, ensure_ascii=False),
        })
        self.charge(job.gdo_val('job_user'), credits)
        return self.respond(self.receipt(job))

    def charge(self, user_id, credits: int):
        """Alpha: payment_credits is not installed on every hub. Charge if it is, else only record credits on the job."""
        try:
            from gdo.payment_credits.module_payment_credits import module_payment_credits  # noqa: F401
        except ImportError:
            return
        # TODO(beta): call payment_credits once its API is confirmed with Mira.
