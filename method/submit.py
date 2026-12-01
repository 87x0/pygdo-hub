import json
import time

from gdo.base.Application import Application
from gdo.base.GDT import GDT
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_Text import GDT_Text
from gdo.hub.GDO_HubJob import GDO_HubJob
from gdo.hub.HubMethod import HubMethod


ARGS_MAX = 65535


class submit(HubMethod):
    """hub.submit --request_id= --action= --args={json} - client: create a job, or return the existing one."""

    def gdo_parameters(self) -> list[GDT]:
        return [
            GDT_String('request_id').maxlen(64),
            GDT_String('action').maxlen(64),
            GDT_Text('args').maxlen(ARGS_MAX),
            GDT_String('token'),
        ]

    def hub_execute(self, user):
        rid = str(self.inp('request_id') or '')
        action = str(self.inp('action') or '')
        args = self.inp('args')
        raw = self._raw_args.get_val('args', '') if self._raw_args else ''
        raw = raw[0] if isinstance(raw, list) and raw else raw
        if len(raw or '') > ARGS_MAX:
            return self.fail('413 Payload Too Large', 'args_too_large')
        if raw and args in (None, ''):
            return self.fail('400 Bad Request', 'args_invalid')
        if isinstance(args, str):
            try:
                args = json.loads(args) if args else {}
            except ValueError:
                return self.fail('400 Bad Request', 'args_not_json')
        args = args or {}
        if not rid or not all(c.isalnum() or c in '_-' for c in rid) or not action or not isinstance(args, dict):
            return self.fail('400 Bad Request', 'bad_request')
        args_json = json.dumps(args, sort_keys=True, separators=(',', ':'))
        if job := GDO_HubJob.for_request(user.get_id(), rid):
            if job.gdo_val('job_action') != action or job.gdo_val('job_args') != args_json:
                return self.fail('409 Conflict', 'request_id_conflict')
            return self.respond(job.to_status())
        job = GDO_HubJob.blank({
            'job_user': user.get_id(), 'job_request': rid, 'job_action': action,
            'job_args': args_json, 'job_status': 'queued', 'job_queued': str(time.time()),
        }).insert()
        return self.respond({'request_id': rid, 'status': 'queued'}, '202 Accepted')
