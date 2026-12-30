"""NetBox event types, so that event rules can send webhooks about systems running out of support."""
from core.models import ObjectType
from dcim.models import Device
from extras.events import EventContext, process_event_rules
from extras.models import EventRule
from netbox.events import EVENT_TYPE_KIND_DANGER, EVENT_TYPE_KIND_WARNING, EventType
from virtualization.models import VirtualMachine

from .fields import NOTIFIED
from .report import rows_of

ENDING, ENDED = "eol_support_ending", "eol_support_ended"
EventType(ENDING, "OS support ends soon", kind=EVENT_TYPE_KIND_WARNING).register()
EventType(ENDED, "OS support ended", kind=EVENT_TYPE_KIND_DANGER).register()
EVENTS = {"ending": ENDING, "ended": ENDED}


def payload(row):
    return {
        "id": row.object.pk,
        "name": row.object.name,
        "type": row.kind,
        "url": row.object.get_absolute_url(),
        "place": str(row.place) if row.place else None,
        "system": row.platform.name,
        "verified": not row.estimate,
        "status": row.status,
        "supported_until": row.until.isoformat(),
        "days_left": row.days,
    }


def announce():
    """Hand every new "ends soon" and "ended" to the matching event rules. Return how many were sent.

    A system is marked only once a rule exists, so a rule added later still gets the current state.
    """
    sent = 0
    rows = rows_of(
        VirtualMachine.objects.filter(status="active").select_related("platform", "cluster"),
        Device.objects.filter(status="active").select_related("platform", "site"),
    )
    for row in rows:
        model = type(row.object)
        before = row.object.custom_field_data.get(NOTIFIED)
        event_type = EVENTS.get(row.status)
        if (before or None) == (row.status if event_type else None):
            continue
        if event_type:
            object_type = ObjectType.objects.get_for_model(model)
            rules = EventRule.objects.filter(enabled=True, event_types__contains=[event_type], object_types=object_type)
            if not rules:
                continue
            process_event_rules(rules, object_type, EventContext(
                event_type=event_type, data=payload(row), object_id=row.object.pk, object=row.object, user=None,
            ))
            sent += 1
        # update() instead of save(): this is bookkeeping, not a change of the system
        data = {**row.object.custom_field_data, NOTIFIED: row.status if event_type else None}
        model.objects.filter(pk=row.object.pk).update(custom_field_data=data)
    return sent
