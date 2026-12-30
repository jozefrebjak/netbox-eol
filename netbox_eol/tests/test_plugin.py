import datetime
import uuid
from unittest.mock import Mock, patch

import requests
from core.models import Job, ObjectType
from dcim.models import Device, Platform
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone
from extras.models import EventRule, Webhook
from users.models import ObjectPermission, User
from virtualization.models import Cluster, ClusterType, VirtualMachine

from netbox_eol.events import ENDED, ENDING, announce
from netbox_eol.fields import DATE, NOTIFIED, SOURCE, ensure_fields
from netbox_eol.jobs import UpdateSupportDates
from netbox_eol.matching import PRODUCTS
from netbox_eol.report import build, counts
from netbox_eol.widgets import SupportWidget

RELEASES = {
    "ubuntu": [{"cycle": "22.04", "eol": "2027-06-01"}, {"cycle": "18.04", "eol": "2023-05-31"}],
    "proxmox-ve": [{"cycle": "9", "eol": False}],
}


def answer(url, **kwargs):
    product = url.rsplit("/", 1)[1].removesuffix(".json")
    return Mock(json=lambda: RELEASES.get(product, []), raise_for_status=lambda: None)


def platform(name, **data):
    return Platform.objects.create(name=name, slug=uuid.uuid4().hex, custom_field_data=data)


class JobTest(TestCase):
    def run_job(self, side_effect=answer):
        job = Job.objects.create(name="test", job_id=uuid.uuid4())
        with patch("netbox_eol.jobs.requests.get", side_effect=side_effect) as get:
            UpdateSupportDates(job).run()
        return get

    def data(self, item):
        item.refresh_from_db()
        return item.custom_field_data

    def test_fills_date_and_source(self):
        item = platform("Ubuntu 22.04.5 LTS")
        self.run_job()
        self.assertEqual(self.data(item)[DATE], "2027-06-01")
        self.assertEqual(self.data(item)[SOURCE], "endoflife.date: ubuntu 22.04")

    def test_no_end_announced(self):
        item = platform("Proxmox VE 9")
        self.run_job()
        self.assertIsNone(self.data(item)[DATE])
        self.assertEqual(self.data(item)[SOURCE], "endoflife.date: proxmox-ve 9")

    def test_manual_date_stays(self):
        ensure_fields()
        item = platform("Ubuntu 22.04.5 LTS", **{DATE: "2032-04-01", SOURCE: None})
        self.run_job()
        self.assertEqual(self.data(item)[DATE], "2032-04-01")

    def test_second_run_writes_nothing(self):
        platform("Ubuntu 22.04.5 LTS")
        self.run_job()
        with patch.object(Platform, "save") as save:
            self.run_job()
        save.assert_not_called()

    def test_one_product_unreachable(self):
        def broken_debian(url, **kwargs):
            if "debian" in url:
                raise requests.ConnectionError("down")
            return answer(url)

        item = platform("Ubuntu 18.04.6 LTS")
        self.run_job(broken_debian)
        self.assertEqual(self.data(item)[DATE], "2023-05-31")

    def test_everything_unreachable_keeps_dates(self):
        item = platform("Ubuntu 22.04.5 LTS")
        self.run_job()
        with self.assertRaises(RuntimeError):
            self.run_job(requests.ConnectionError("down"))
        self.assertEqual(self.data(item)[DATE], "2027-06-01")

    def test_only_product_names_leave_netbox(self):
        platform("Ubuntu 22.04.5 LTS")
        get = self.run_job()
        urls = [call.args[0] for call in get.call_args_list]
        self.assertEqual(urls, [f"https://endoflife.date/api/{p}.json" for p in PRODUCTS])


class PagesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        ensure_fields()
        today = timezone.localdate()
        cluster = Cluster.objects.create(name="c1", type=ClusterType.objects.create(name="t1", slug="t1"))

        def vm(name, days=None, source="endoflife.date: x 1", status="active", system=None):
            until = (today + datetime.timedelta(days=days)).isoformat() if days is not None else None
            item = platform(system or f"System of {name}", **{DATE: until, SOURCE: source})
            return VirtualMachine.objects.create(name=name, cluster=cluster, platform=item, status=status)

        vm("vm-ended", -1, system="Debian GNU/Linux 9 (64-bit)")
        vm("vm-last-day", 0)
        vm("vm-ending", 180)
        vm("vm-supported", 181)
        vm("vm-no-end")
        vm("vm-unknown", source=None)
        vm("vm-off", -100, status="offline")
        cls.admin = User.objects.create_user("admin1", is_superuser=True)
        cls.nobody = User.objects.create_user("nobody1")

    def test_statuses(self):
        self.assertEqual({r.object.name: r.status for r in build(self.admin)}, {
            "vm-ended": "ended", "vm-last-day": "ending", "vm-ending": "ending",
            "vm-supported": "supported", "vm-no-end": "supported", "vm-unknown": "unknown",
        })

    def test_worst_first(self):
        self.assertEqual([r.object.name for r in build(self.admin)][:3], ["vm-ended", "vm-last-day", "vm-ending"])

    def test_powered_off_only_on_request(self):
        self.assertEqual(build(self.admin, include_inactive=True)[0].object.name, "vm-off")

    def test_counts(self):
        self.assertEqual([c["count"] for c in counts(build(self.admin))], [1, 2, 1, 2])

    def test_user_sees_only_what_is_allowed(self):
        self.assertEqual(build(self.nobody), [])
        permission = ObjectPermission.objects.create(name="one", actions=["view"], constraints={"name": "vm-ending"})
        permission.object_types.add(ObjectType.objects.get_for_model(VirtualMachine))
        permission.users.add(self.nobody)
        user = User.objects.get(pk=self.nobody.pk)
        self.assertEqual([r.object.name for r in build(user)], ["vm-ending"])

    def test_page(self):
        url = reverse("plugins:netbox_eol:support")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.admin)
        page = self.client.get(url)
        self.assertContains(page, "vm-ended")
        self.assertContains(page, "not verified", count=1)
        self.assertNotContains(page, "vm-off")
        page = self.client.get(url, {"status": "ended", "all": "1"})
        self.assertContains(page, "vm-off")
        self.assertNotContains(page, "vm-supported")
        self.assertEqual(self.client.get(url, {"status": "<nonsense>"}).status_code, 200)

    def test_widget(self):
        request = RequestFactory().get("/")
        request.user = self.admin
        html = SupportWidget().render(request)
        self.assertIn("vm-ended", html)
        self.assertNotIn("vm-supported", html)

    def rule(self, *event_types):
        webhook = Webhook.objects.create(name="hook", payload_url="https://example.com/hook")
        rule = EventRule.objects.create(
            name="rule", event_types=list(event_types), action_type="webhook", action_object=webhook
        )
        rule.object_types.set([ObjectType.objects.get_for_model(m) for m in (VirtualMachine, Device)])

    def announce(self):
        with patch("extras.event_rules.get_queue") as queue:
            sent = announce()
        calls = [c.kwargs for c in queue.return_value.enqueue.call_args_list]
        self.assertEqual(len(calls), sent)
        return {c["data"]["name"]: c for c in calls}

    def test_each_change_is_announced_once(self):
        self.assertEqual(self.announce(), {})
        self.rule(ENDING, ENDED)
        calls = self.announce()
        self.assertEqual(set(calls), {"vm-ended", "vm-last-day", "vm-ending"})
        self.assertEqual(calls["vm-ended"]["event_type"], ENDED)
        data = calls["vm-ended"]["data"]
        self.assertEqual((data["status"], data["days_left"], data["verified"]), ("ended", -1, False))
        self.assertEqual(self.announce(), {})

    def test_ending_then_ended(self):
        self.rule(ENDING, ENDED)
        self.announce()
        vm = VirtualMachine.objects.get(name="vm-ending")
        yesterday = timezone.localdate() - datetime.timedelta(days=1)
        vm.platform.custom_field_data[DATE] = yesterday.isoformat()
        vm.platform.save()
        self.assertEqual(self.announce()["vm-ending"]["event_type"], ENDED)

    def test_upgrade_clears_the_mark(self):
        self.rule(ENDED)
        self.announce()
        vm = VirtualMachine.objects.get(name="vm-ended")
        self.assertEqual(vm.custom_field_data[NOTIFIED], "ended")
        vm.platform = VirtualMachine.objects.get(name="vm-supported").platform
        vm.save()
        self.assertEqual(self.announce(), {})
        vm.refresh_from_db()
        self.assertIsNone(vm.custom_field_data[NOTIFIED])
