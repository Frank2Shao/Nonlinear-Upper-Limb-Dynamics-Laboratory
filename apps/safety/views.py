"""Public safety content views."""

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from .services import current_risk_notice


def risk_notice(request: HttpRequest) -> HttpResponse:
    """Show the current Risk Notice version."""
    notice = current_risk_notice()
    if notice is None:
        raise Http404
    return render(request, "safety/risk_notice.html", {"notice": notice})
