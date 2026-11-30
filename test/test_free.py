from unittest import TestCase
from unittest.mock import Mock, patch

from gdo.base.Application import Application
from gdo.hub.method.done import done
from gdo.hub.method.free import free


class HubFreeTest(TestCase):
    def test_only_the_successful_claim_returns_the_assignment(self):
        for claimed in (0, 1):
            with self.subTest(claimed=claimed), \
                 patch.object(Application, 'get_mode'), \
                 patch.object(Application, 'IS_HTTP', True), \
                 patch('gdo.hub.method.free.module_hub.instance') as hub, \
                 patch('gdo.hub.method.free.GDO_HubJob.table') as table, \
                 patch.object(Application, 'db') as database:
                method = free()
                method.inp = Mock(return_value='wind_question')
                method.respond = Mock()
                hub.return_value.cfg_timeout.return_value = 300
                database.return_value.query.return_value.rowcount = claimed
                selected = table.return_value.select.return_value.where.return_value.order.return_value
                job = selected.first.return_value.nocache.return_value.exec.return_value.fetch_object.return_value
                job.get_id.return_value = '7'
                job.gdo_val.side_effect = {'job_request': 'forewind-test', 'job_action': 'wind_question'}.__getitem__
                job.args.return_value = {'turbine': '1'}
                method.hub_execute(Mock(get_id=Mock(return_value='8')))
                if claimed:
                    method.respond.assert_called_once_with({
                        'job': 7, 'request_id': 'forewind-test', 'action': 'wind_question',
                        'args': {'turbine': '1'}, 'timeout': 300,
                    })
                else:
                    method.respond.assert_called_once_with({}, '204 No Content')
                table.return_value.get_by_id.assert_not_called()

    def test_completion_reads_the_claimed_row_without_the_object_cache(self):
        with (patch.object(Application, 'get_mode'),
              patch('gdo.hub.method.done.GDO_HubJob.table') as table):
            method = done()
            method.inp = Mock(return_value='7')
            method.respond = Mock()
            method.receipt = Mock()
            select = table.return_value.select.return_value
            query = select.where.return_value.first.return_value.nocache.return_value
            job = query.exec.return_value.fetch_object.return_value
            job.gdo_val.return_value = 'done'
            method.hub_execute(Mock(get_id=Mock(return_value='8')))
            select.where.assert_called_once_with('job_id=7 AND job_sink=8')
            query.exec.assert_called_once_with()
            method.receipt.assert_called_once_with(job)
            method.respond.assert_called_once_with(method.receipt.return_value)
