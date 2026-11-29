from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from gdo.core.GDO_Permission import GDO_Permission
from gdo.hub.module_hub import module_hub
from gdo.sink.module_sink import module_sink


class HubInstallTest(IsolatedAsyncioTestCase):
    async def test_hub_depends_on_sink_and_uses_its_identity_seed(self):
        hub = module_hub()
        self.assertIn('sink', hub.gdo_dependencies())
        with (patch.object(GDO_Permission, 'get_or_create') as permission,
              patch.object(module_sink, 'ensure_mc_identity') as seed):
            await hub.gdo_install()
        permission.assert_called_once_with('sink')
        seed.assert_awaited_once_with()
