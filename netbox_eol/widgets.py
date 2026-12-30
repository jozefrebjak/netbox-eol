from django.template.loader import render_to_string
from extras.dashboard.utils import register_widget
from extras.dashboard.widgets import DashboardWidget

from .report import build, counts


@register_widget
class SupportWidget(DashboardWidget):
    description = "Running systems whose support has ended or ends soon."
    default_title = "OS support"
    width = 6
    height = 5

    def render(self, request):
        rows = build(request.user)
        return render_to_string("netbox_eol/widget.html", {
            "counts": counts(rows),
            "rows": [r for r in rows if r.status in ("ended", "ending")],
        })
