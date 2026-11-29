from django.contrib.staticfiles.testing import StaticLiveServerTestCase

from tests.browser_runner import run_node_scenario
from tests.risk_notice import ensure_approved_notice


class RiskNoticeBrowserTests(StaticLiveServerTestCase):
    def setUp(self):
        ensure_approved_notice()

    def test_risk_notice_desktop_mobile_keyboard_and_no_javascript(self):
        run_node_scenario(
            "risk-notice.mjs",
            self.live_server_url,
        )
