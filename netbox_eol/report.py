import datetime
from dataclasses import dataclass

from dcim.models import Device
from django.utils import timezone
from netbox.plugins import get_plugin_config
from virtualization.models import VirtualMachine

from .fields import DATE, SOURCE
from .matching import is_estimate

# status: (label, colour), worst first
STATUSES = {
    "ended": ("Ended", "red"),
    "ending": ("Ends soon", "orange"),
    "unknown": ("Unknown", "gray"),
    "supported": ("Supported", "green"),
}


@dataclass
class Row:
    object: object
    kind: str
    place: object
    platform: object
    until: datetime.date | None
    status: str
    days: int | None
    estimate: bool

    @property
    def label(self):
        return STATUSES[self.status][0]

    @property
    def color(self):
        return STATUSES[self.status][1]

    @property
    def overdue(self):
        return -self.days


def build(user, include_inactive=False):
    """Every VM and device the user may see, those with the least support left first."""
    vms = VirtualMachine.objects.restrict(user, "view").select_related("platform", "cluster")
    devices = Device.objects.restrict(user, "view").select_related("platform", "site")
    if not include_inactive:
        vms, devices = vms.filter(status="active"), devices.filter(status="active")
    return rows_of(vms, devices)


def rows_of(vms, devices):
    today, warn = timezone.localdate(), get_plugin_config("netbox_eol", "warn_days")
    rows = []
    for kind, objects in (("VM", vms), ("Device", devices)):
        for obj in objects:
            data = obj.platform.custom_field_data if obj.platform else {}
            until = datetime.date.fromisoformat(data[DATE]) if data.get(DATE) else None
            days = (until - today).days if until else None
            if until:
                status = "ended" if days < 0 else "ending" if days <= warn else "supported"
            else:
                status = "supported" if data.get(SOURCE) else "unknown"
            rows.append(Row(
                object=obj, kind=kind, place=obj.cluster if kind == "VM" else obj.site, platform=obj.platform,
                until=until, status=status, days=days, estimate=bool(obj.platform and is_estimate(obj.platform.name)),
            ))
    order = list(STATUSES)
    rows.sort(key=lambda r: (order.index(r.status), r.until or datetime.date.max, str(r.object).lower()))
    return rows


def counts(rows):
    return [
        {"status": s, "label": label, "color": color, "count": sum(r.status == s for r in rows)}
        for s, (label, color) in STATUSES.items()
    ]
