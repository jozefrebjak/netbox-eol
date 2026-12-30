# netbox-eol

[![CI](https://github.com/jozefrebjak/netbox-eol/actions/workflows/ci.yml/badge.svg)](https://github.com/jozefrebjak/netbox-eol/actions/workflows/ci.yml)

NetBox plugin that shows how long the operating systems of your VMs and devices are supported.

- Once a day it downloads the public dates from [endoflife.date](https://endoflife.date) and stores them on the platforms. Nothing from NetBox is sent there.
- **OS support** in the menu lists every VM and device, those with the least support left first.
- The dashboard widget **OS support** shows the running systems whose support has ended or ends soon.
- Webhooks: two event types for the event rules of NetBox, **OS support ends soon** and **OS support ended**.

It adds no database tables, only custom fields: `support_until` and `support_source` on platforms, and a hidden `support_notified` on VMs and devices.

## Install

Requires NetBox 4.7.

```shell
pip install https://github.com/jozefrebjak/netbox-eol/archive/refs/tags/v0.2.0.tar.gz
```

```python
PLUGINS = ["netbox_eol"]

# optional: how many days before the end a system is shown as "Ends soon"
PLUGINS_CONFIG = {"netbox_eol": {"warn_days": 180}}
```

Restart NetBox and its worker. The worker runs the first update right after it starts.

## Webhooks

1. **Operations → Webhooks → Add**: the URL, and a secret if the receiver checks the `X-Hook-Signature` header (HMAC-SHA512 of the body).
2. **Operations → Event Rules → Add**: object types *Virtual Machine* and *Device*, event types *OS support ends soon* and *OS support ended*, action *Webhook*.

The next daily run sends one request for every active system that already is in that state. After that, a system is sent again only when its state changes. The body, unless the webhook has its own template:

```json
{
  "event": "eol_support_ended",
  "timestamp": "2026-12-30T13:00:00+00:00",
  "object_type": "virtualization.virtualmachine",
  "data": {
    "id": 12,
    "name": "web-01",
    "type": "VM",
    "url": "/virtualization/virtual-machines/12/",
    "place": "cluster-1",
    "system": "Ubuntu 20.04.6 LTS",
    "verified": true,
    "status": "ended",
    "supported_until": "2025-05-31",
    "days_left": -578
  }
}
```

`verified` is `false` when the system is only the type picked for the VM in the hypervisor.

This is about the support of the whole system. The plugin does not know which packages in it need an update.

## How platforms are matched

By name: `Ubuntu 22.04.5 LTS`, `Debian GNU/Linux 12 (bookworm)`, `VMware ESXi 6.5.0`, `Proxmox VE 9`, and FreeBSD, CentOS, RHEL, Oracle Linux and Photon OS. The rules are in `netbox_eol/matching.py`.

- A name that does not tell one release, such as `CentOS 4/5/6 (64-bit)`, stays **Unknown**.
- A name ending in `(64-bit)` is only the type picked for the VM in the hypervisor, so it is marked **not verified**.
- To set a date by hand, edit the platform, enter the date and clear the source. The plugin then leaves it alone.

The dates mean the free standard support, without paid extensions such as Ubuntu Pro.

## Development

The tests need a NetBox checkout with PostgreSQL and Redis, see `.github/workflows/ci.yml`:

```shell
python manage.py test netbox_eol
ruff check .
```

## License

Apache 2.0
