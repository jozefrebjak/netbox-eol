from core.models import ObjectType
from dcim.models import Device, Platform
from extras.models import CustomField
from virtualization.models import VirtualMachine

DATE, SOURCE, NOTIFIED = "support_until", "support_source", "support_notified"

FIELDS = (
    (DATE, "date", "Supported until", (Platform,), {
        "description": "Filled daily. To set it by hand, enter the date and clear the source.",
    }),
    (SOURCE, "text", "Support source", (Platform,), {
        "description": "Where the date comes from. Empty: the date was entered by hand.",
    }),
    # What was already sent for a system, so that each change is announced once
    (NOTIFIED, "text", "Support event sent", (VirtualMachine, Device), {
        "ui_visible": "hidden", "ui_editable": "hidden",
    }),
)


def ensure_fields():
    for name, kind, label, models, extra in FIELDS:
        field, created = CustomField.objects.get_or_create(
            name=name, defaults={"type": kind, "label": label, "group_name": "Support", **extra}
        )
        if created:
            field.object_types.set([ObjectType.objects.get_for_model(m) for m in models])
