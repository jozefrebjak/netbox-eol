from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render
from django.views.generic import View

from .report import STATUSES, build, counts


class SupportView(LoginRequiredMixin, View):
    def get(self, request):
        everything = request.GET.get("all") == "1"
        status = request.GET.get("status")
        rows = build(request.user, include_inactive=everything)
        return render(request, "netbox_eol/support.html", {
            "counts": counts(rows),
            "rows": [r for r in rows if r.status == status] if status in STATUSES else rows,
            "status": status if status in STATUSES else "",
            "everything": everything,
        })
