"""Admin workflow for Risk Notice versions."""

from typing import ClassVar

from django.contrib import admin, messages

from .models import RiskNoticeVersion
from .services import activate_risk_notice


@admin.register(RiskNoticeVersion)
class RiskNoticeVersionAdmin(admin.ModelAdmin):
    """Versions are never edited or deleted: registrations refer to the one accepted.

    A new approved text is added as a new version and then made current.
    """

    list_display = ("version", "is_current", "created_at", "activated_at")
    actions: ClassVar[list[str]] = ["make_current"]

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        metadata = ("is_current", "created_at", "activated_at")
        return (*metadata, "version", "body") if obj else metadata

    def save_model(self, request, obj, form, change):
        if not change:
            super().save_model(request, obj, form, change)

    @admin.action(permissions=["change"], description="Make selected version current")
    def make_current(self, request, queryset):
        selected = list(queryset[:2])
        if len(selected) != 1:
            self.message_user(request, "Select exactly one version.", messages.ERROR)
            return
        version = selected[0]
        activate_risk_notice(version.pk)
        self.log_change(request, version, "Made Risk Notice version current.")
        self.message_user(
            request, "Current Risk Notice version updated.", messages.SUCCESS
        )
