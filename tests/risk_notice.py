"""The approved Risk Notice for tests that need it after a database flush.

Browser tests run on TransactionTestCase, which empties the database between
tests and so removes the version added by the data migration.
"""

import importlib

from apps.safety.models import RiskNoticeVersion
from apps.safety.services import activate_risk_notice

_migration = importlib.import_module("apps.safety.migrations.0002_formal_risk_notice")
APPROVED_VERSION = _migration.VERSION


def ensure_approved_notice() -> RiskNoticeVersion:
    notice, _ = RiskNoticeVersion.objects.get_or_create(
        version=APPROVED_VERSION, defaults={"body": _migration.BODY}
    )
    activate_risk_notice(notice.pk)
    return notice
