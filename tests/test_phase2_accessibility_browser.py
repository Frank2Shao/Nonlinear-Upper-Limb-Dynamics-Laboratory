from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings

from tests.browser_runner import run_node_scenario
from tests.risk_notice import ensure_approved_notice


@override_settings(
    DEBUG=False,
    ROOT_URLCONF="tests.error_urls",
)
class PhaseTwoAccessibilityBrowserTests(StaticLiveServerTestCase):
    def setUp(self):
        ensure_approved_notice()

    def test_public_pages_meet_phase_two_accessibility_risk_checks(self):
        run_node_scenario(
            "phase2-accessibility.mjs",
            self.live_server_url,
            timeout=180,
        )
