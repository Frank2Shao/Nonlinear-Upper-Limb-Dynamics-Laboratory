import pytest
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.urls import reverse

from apps.safety.models import RiskNoticeVersion
from apps.safety.services import activate_risk_notice

pytestmark = pytest.mark.django_db

# Added and made current by the safety data migration.
APPROVED = "2026-11-24"


@pytest.fixture
def versions():
    return tuple(
        RiskNoticeVersion.objects.create(version=label, body=f"Sample content {label}.")
        for label in ("test-1", "test-2")
    )


def test_switch_preserves_original_version(versions):
    old, new = versions
    activate_risk_notice(old.pk)
    old.refresh_from_db()
    previous_activation = old.activated_at
    activate_risk_notice(new.pk)
    old.refresh_from_db()
    new.refresh_from_db()
    assert not old.is_current
    assert old.activated_at == previous_activation
    assert old.body == "Sample content test-1."
    assert new.is_current
    assert new.activated_at is not None
    activate_risk_notice(new.pk)
    assert RiskNoticeVersion.objects.get(pk=new.pk).activated_at == new.activated_at


def test_database_rejects_two_current_versions(versions):
    old, new = versions
    RiskNoticeVersion.objects.update(is_current=False)
    RiskNoticeVersion.objects.filter(pk=old.pk).update(is_current=True)
    with pytest.raises(IntegrityError), transaction.atomic():
        RiskNoticeVersion.objects.filter(pk=new.pk).update(is_current=True)


def test_admin_lists_versions(admin_client, versions):
    response = admin_client.get(reverse("admin:safety_risknoticeversion_changelist"))
    assert response.status_code == 200
    assert APPROVED.encode() in response.content


def test_admin_can_activate_one_version(admin_client, versions):
    url = reverse("admin:safety_risknoticeversion_changelist")
    old, new = versions
    action = {"action": "make_current", "index": 0}
    admin_client.post(url, {**action, "_selected_action": [old.pk, new.pk]})
    assert RiskNoticeVersion.objects.get(is_current=True).version == APPROVED
    assert (
        admin_client.post(url, {**action, "_selected_action": [new.pk]}).status_code
        == 302
    )
    assert RiskNoticeVersion.objects.get(is_current=True) == new


def test_view_only_staff_cannot_activate(client, django_user_model, versions):
    staff = django_user_model.objects.create_user(
        username="safety-viewer", email="safety-viewer@example.test", is_staff=True
    )
    staff.user_permissions.add(
        Permission.objects.get(
            content_type__app_label="safety", codename="view_risknoticeversion"
        )
    )
    client.force_login(staff)
    url = reverse("admin:safety_risknoticeversion_changelist")
    assert client.get(url).status_code == 200
    client.post(
        url,
        {"action": "make_current", "_selected_action": [versions[0].pk], "index": 0},
    )
    assert RiskNoticeVersion.objects.get(is_current=True).version == APPROVED


def test_admin_adds_versions_but_never_edits_or_deletes_them(admin_client, versions):
    add_url = reverse("admin:safety_risknoticeversion_add")
    response = admin_client.post(add_url, {"version": "2027-01-01", "body": "New text"})
    assert response.status_code == 302
    assert not RiskNoticeVersion.objects.get(version="2027-01-01").is_current

    old = versions[0]
    change_url = reverse("admin:safety_risknoticeversion_change", args=[old.pk])
    admin_client.post(change_url, {"version": "renamed", "body": "Replacement"})
    stored = RiskNoticeVersion.objects.get(pk=old.pk)
    assert stored.version == old.version
    assert stored.body == old.body
    delete_url = reverse("admin:safety_risknoticeversion_delete", args=[old.pk])
    assert admin_client.post(delete_url, {"post": "yes"}).status_code == 403
