import datetime

import requests
from core.models import ObjectType
from dcim.models import Platform
from extras.models import CustomField
from netbox.jobs import JobRunner, system_job
from utilities.proxy import resolve_proxies

from .matching import PRODUCTS, match

DATE, SOURCE = "support_until", "support_source"


def ensure_fields():
    platform = ObjectType.objects.get_for_model(Platform)
    for name, kind, label, text in (
        (DATE, "date", "Supported until", "Filled daily. To set it by hand, enter the date and clear the source."),
        (SOURCE, "text", "Support source", "Where the date comes from. Empty: the date was entered by hand."),
    ):
        field, created = CustomField.objects.get_or_create(
            name=name, defaults={"type": kind, "label": label, "description": text, "group_name": "Support"}
        )
        if created:
            field.object_types.add(platform)


@system_job(interval=24 * 60)
class UpdateSupportDates(JobRunner):
    """Download the public support dates and store them on the platforms."""

    class Meta:
        name = "OS support dates"

    def run(self, *args, **kwargs):
        ensure_fields()
        releases = {}
        for product in PRODUCTS:
            url = f"https://endoflife.date/api/{product}.json"
            try:
                answer = requests.get(url, timeout=15, proxies=resolve_proxies(url=url), headers={"User-Agent": "netbox-eol"})
                answer.raise_for_status()
                releases[product] = {str(r["cycle"]): r["eol"] for r in answer.json()}
            except (requests.RequestException, ValueError, KeyError) as error:
                # Keep the dates we have
                self.logger.warning(f"{product}: {error}")
        if not releases:
            raise RuntimeError("endoflife.date cannot be read, the dates stay as they are")

        changed = 0
        for platform in Platform.objects.all():
            data = platform.custom_field_data
            if data.get(DATE) and not data.get(SOURCE):
                continue  # entered by hand
            found = match(platform.name)
            if not found or found[1] not in releases.get(found[0], {}):
                continue
            eol = releases[found[0]][found[1]]
            # A boolean instead of a date: no end announced (false), or ended on an unknown day (true)
            if eol is True:
                self.logger.warning(f"{platform}: support ended, the date is not known")
                continue
            new = {DATE: eol or None, SOURCE: f"endoflife.date: {found[0]} {found[1]}"}
            if new[DATE]:
                datetime.date.fromisoformat(new[DATE])
            if any(data.get(k) != v for k, v in new.items()):
                platform.snapshot()
                data.update(new)
                platform.save()
                changed += 1
        self.logger.info(f"{changed} platform(s) updated")
