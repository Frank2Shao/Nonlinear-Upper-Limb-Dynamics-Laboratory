"""Add the USU-approved Risk Notice (version 2026-11-24) and make it current.

The three paragraphs are copied word for word from the approved notice
(design_document.md, "Risk Notice — 正式版本"). Earlier versions are kept,
because registrations refer to the version each member accepted.
"""

from django.db import migrations
from django.utils import timezone

VERSION = "2026-11-24"
BODY = (
    "Participation in armwrestling is voluntary. Armwrestling involves physical "
    "exertion against an opponent. Injuries can occur even when safety rules are "
    "followed and the activity is supervised. Possible injuries include muscle "
    "strains, tendon or ligament injuries, joint sprains or dislocations, and "
    "fractures.\n\n"
    "Before taking part, consider any previous injuries or health conditions that "
    "may affect your ability to participate safely. Examples include previous "
    "shoulder, elbow or wrist injuries, other musculoskeletal conditions, "
    "cardiovascular or cerebrovascular disease, osteoporosis, and neurological "
    "conditions. If you are unsure whether you should take part, seek advice from a "
    "health professional before participating.\n\n"
    "Attend the safety briefing before taking part and participate under the "
    "supervision of the person in charge. You may stop at any time. Stop immediately "
    "if you experience pain, numbness, dizziness or other discomfort, or if the "
    "person in charge asks you to stop. Tell the person in charge if you feel unwell "
    "or are injured."
)


def add_formal_notice(apps, schema_editor):
    RiskNoticeVersion = apps.get_model("safety", "RiskNoticeVersion")
    notice, _ = RiskNoticeVersion.objects.get_or_create(
        version=VERSION, defaults={"body": BODY}
    )
    if notice.body != BODY:
        raise RuntimeError(f"Version {VERSION} exists with different text.")
    RiskNoticeVersion.objects.exclude(pk=notice.pk).filter(is_current=True).update(
        is_current=False
    )
    if not notice.is_current:
        RiskNoticeVersion.objects.filter(pk=notice.pk).update(
            is_current=True, activated_at=timezone.now()
        )


class Migration(migrations.Migration):
    dependencies = [
        ("safety", "0001_initial"),
    ]

    # Reversing keeps the version: registrations may already refer to it.
    operations = [
        migrations.RunPython(add_formal_notice, migrations.RunPython.noop),
    ]
