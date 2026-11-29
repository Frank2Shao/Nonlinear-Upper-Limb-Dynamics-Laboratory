import importlib.util
import re

import pytest
from django.conf import settings
from django.urls import reverse

from apps.safety.models import RiskNoticeVersion
from apps.safety.services import activate_risk_notice, current_risk_notice

# The USU-approved text (design_document.md), kept separate from the migration
# so a change to either one fails this test.
APPROVED_PARAGRAPHS = (
    "Participation in armwrestling is voluntary. Armwrestling involves physical "
    "exertion against an opponent. Injuries can occur even when safety rules are "
    "followed and the activity is supervised. Possible injuries include muscle "
    "strains, tendon or ligament injuries, joint sprains or dislocations, and "
    "fractures.",
    "Before taking part, consider any previous injuries or health conditions that "
    "may affect your ability to participate safely. Examples include previous "
    "shoulder, elbow or wrist injuries, other musculoskeletal conditions, "
    "cardiovascular or cerebrovascular disease, osteoporosis, and neurological "
    "conditions. If you are unsure whether you should take part, seek advice from a "
    "health professional before participating.",
    "Attend the safety briefing before taking part and participate under the "
    "supervision of the person in charge. You may stop at any time. Stop immediately "
    "if you experience pain, numbness, dizziness or other discomfort, or if the "
    "person in charge asks you to stop. Tell the person in charge if you feel unwell "
    "or are injured.",
)
ON_SITE = (
    "You will also be asked to sign the participant acknowledgement on site "
    "before taking part."
)


@pytest.mark.django_db
def test_migration_makes_the_approved_version_current():
    notice = current_risk_notice()

    assert notice.version == "2026-11-24"
    assert notice.body == "\n\n".join(APPROVED_PARAGRAPHS)
    assert notice.activated_at is not None
    assert RiskNoticeVersion.objects.filter(is_current=True).count() == 1


@pytest.mark.django_db
def test_page_shows_the_approved_notice_publicly(client):
    response = client.get(reverse("safety:risk_notice"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "<title>Risk Notice | NULDL Armwrestling Club</title>" in content
    assert '<meta name="robots" content="index, follow">' in content
    assert "<h1>Armwrestling Activity Risk Notice</h1>" in content
    assert "Organiser: Nonlinear Upper Limb Dynamics Laboratory" in content
    assert "Notice version <strong>2026-11-24</strong>" in content
    for paragraph in APPROVED_PARAGRAPHS:
        assert f"<p>{paragraph}</p>" in content
    assert ON_SITE in content
    assert content.index(APPROVED_PARAGRAPHS[-1]) < content.index(ON_SITE)
    assert "DRAFT" not in content


@pytest.mark.django_db
def test_page_has_no_form(client):
    content = client.get(reverse("safety:risk_notice")).content.decode().lower()

    for markup in ("<form", "<input", "csrfmiddlewaretoken"):
        assert markup not in content


@pytest.mark.django_db
def test_page_follows_the_current_version(client):
    newer = RiskNoticeVersion.objects.create(version="2027-01-01", body="Newer text.")
    activate_risk_notice(newer.pk)

    content = client.get(reverse("safety:risk_notice")).content.decode()

    assert "Notice version <strong>2027-01-01</strong>" in content
    assert "<p>Newer text.</p>" in content
    assert APPROVED_PARAGRAPHS[0] not in content


@pytest.mark.django_db
def test_page_is_not_found_without_a_current_version(client):
    RiskNoticeVersion.objects.update(is_current=False)

    assert client.get(reverse("safety:risk_notice")).status_code == 404


@pytest.mark.django_db
def test_beginners_page_links_to_the_notice_inside_the_risk_panel(client):
    path = reverse("safety:risk_notice")
    content = client.get(reverse("beginners_safety")).content.decode()

    assert re.search(
        rf'<div class="risk-panel">.*?data-risk-notice-link href="{path}">'
        r"Read the Risk Notice</a>.*?</div>",
        content,
        re.DOTALL,
    )


@pytest.mark.parametrize(
    "url_name", ["home", "about", "beginners_safety", "events:list"]
)
@pytest.mark.django_db
def test_header_has_no_risk_notice_item(client, url_name):
    content = client.get(reverse(url_name)).content.decode()
    header = content.split("</header>")[0]

    assert reverse("safety:risk_notice") not in header
    assert "Draft Risk Notice" not in content


def test_the_draft_switch_and_preview_settings_are_gone():
    assert not hasattr(settings, "RISK_NOTICE_DRAFT_VISIBLE")
    assert importlib.util.find_spec("config.settings.preview") is None
