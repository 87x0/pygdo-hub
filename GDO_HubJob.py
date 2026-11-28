import json
import time

from gdo.base.GDO import GDO
from gdo.base.GDT import GDT
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.core.GDT_Enum import GDT_Enum
from gdo.core.GDT_Float import GDT_Float
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_Text import GDT_Text
from gdo.core.GDT_UInt import GDT_UInt
from gdo.core.GDT_User import GDT_User


class GDT_HubStatus(GDT_Enum):
    def gdo_choices(self) -> dict:
        return {'queued': 'queued', 'running': 'running', 'done': 'done', 'failed': 'failed'}


class GDO_HubJob(GDO):
    """One job per (user, request_id). Times are epoch seconds (float)."""

    def gdo_columns(self) -> list[GDT]:
        return [
            GDT_AutoInc('job_id'),
            GDT_User('job_user').not_null(),
            GDT_String('job_request').maxlen(64).not_null(),
            GDT_String('job_action').maxlen(64).not_null(),
            GDT_Text('job_args'),
            GDT_HubStatus('job_status').not_null().initial('queued'),
            GDT_User('job_sink'),
            GDT_Float('job_queued'),
            GDT_Float('job_started'),
            GDT_Float('job_finished'),
            GDT_Float('job_seconds'),
            GDT_UInt('job_credits'),
            GDT_Text('job_result'),
        ]

    @classmethod
    def for_request(cls, user_id, request_id: str) -> 'GDO_HubJob|None':
        rid = request_id.replace("'", "")
        return cls.table().select().where(f"job_user={int(user_id)} AND job_request='{rid}'").first().nocache().exec().fetch_object()

    def args(self) -> dict:
        return json.loads(self.gdo_val('job_args') or '{}')

    def result(self):
        val = self.gdo_val('job_result')
        return json.loads(val) if val else None

    def fnum(self, key):
        val = self.gdo_val(key)
        return float(val) if val not in (None, '') else None

    def to_status(self) -> dict:
        return {
            'request_id': self.gdo_val('job_request'),
            'status': self.gdo_val('job_status'),
            'result': self.result(),
            'seconds': self.fnum('job_seconds'),
            'credits': int(self.fnum('job_credits')) if self.fnum('job_credits') is not None else None,
        }

    def expire_if_overdue(self, timeout: int) -> 'GDO_HubJob':
        """Alpha rule: a running job past the timeout fails (not billed, not reassigned)."""
        started = self.fnum('job_started')
        if self.gdo_val('job_status') == 'running' and started and time.time() - started > timeout:
            self.save_vals({'job_status': 'failed', 'job_finished': str(time.time())})
        return self
