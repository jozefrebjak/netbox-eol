# netbox-eol

[![CI](https://github.com/jozefrebjak/netbox-eol/actions/workflows/ci.yml/badge.svg)](https://github.com/jozefrebjak/netbox-eol/actions/workflows/ci.yml)
[![NetBox](https://img.shields.io/badge/NetBox-4.7-00857d)](#requirements)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776ab?logo=python&logoColor=white)](#requirements)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-green)](LICENSE)

NetBox plugin that shows how long the operating systems of your VMs and devices are supported, with dates from [endoflife.date](https://endoflife.date).

![List of systems, those with the least support left first](docs/systems.png)

## Features

- **One list of all VMs and devices**, those with the least support left first.
- **Dashboard widget** with the active systems whose support has ended or ends soon.
- **Webhooks** when the support of a system ends soon and when it has ended, each sent once.
- **Daily update** of the dates by the NetBox worker, no cron needed.
- **Your own dates** for systems endoflife.date doesn't know. The plugin leaves them alone.
- **No database tables.** Everything is in custom fields, so the dates are also in the NetBox API.

> [!NOTE]
> The plugin only downloads public dates. Nothing from your NetBox is sent to endoflife.date.

## Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Dashboard widget](#dashboard-widget)
- [Configuration](#configuration)
- [Webhooks](#webhooks)
- [How platforms are matched](#how-platforms-are-matched)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Requirements

| Plugin | NetBox | Python |
| --- | --- | --- |
| 0.2, 0.3 | 4.7 | 3.12 or newer |

- VMs and devices with a **platform** set, see [how platforms are matched](#how-platforms-are-matched)
- A running NetBox worker (`netbox-rq`, or `netbox-worker` in Docker)
- HTTPS access from the worker to `endoflife.date`, directly or through the proxy set in NetBox

## Installation

Back up the database first, as before any change of plugins.

### Docker

For [netbox-docker](https://github.com/netbox-community/netbox-docker). The plugin has to be in the image, so build your own on top of the official one.

1. Add the build to `docker-compose.override.yml`. Set `FROM` to the NetBox image you run now:

   ```yaml
   services:
     netbox:
       image: netbox-custom:v4.7.8
       pull_policy: never
       build:
         dockerfile_inline: |
           FROM docker.io/netboxcommunity/netbox:v4.7.8-5.1.2
           RUN /usr/local/bin/uv pip install https://github.com/jozefrebjak/netbox-eol/archive/refs/tags/v0.3.0.tar.gz
     netbox-worker:
       image: netbox-custom:v4.7.8
       pull_policy: never
   ```

2. Enable the plugin in `configuration/plugins.py`:

   ```python
   PLUGINS = ["netbox_eol"]
   ```

3. Build the image and start it:

   ```bash
   docker compose build netbox
   docker compose up -d --wait
   ```

> [!IMPORTANT]
> The worker needs the same image as NetBox. With the official image it doesn't know the plugin and won't start.

If you already build your own image, only add the `RUN` line to it and `netbox_eol` to `PLUGINS`.

### Standard install

For NetBox in `/opt/netbox`:

```bash
echo "netbox-eol @ https://github.com/jozefrebjak/netbox-eol/archive/refs/tags/v0.3.0.tar.gz" | sudo tee -a /opt/netbox/local_requirements.txt
sudo /opt/netbox/venv/bin/pip install -r /opt/netbox/local_requirements.txt
```

Enable the plugin in `/opt/netbox/netbox/netbox/configuration.py`:

```python
PLUGINS = ["netbox_eol"]
```

```bash
sudo systemctl restart netbox netbox-rq
```

`local_requirements.txt` makes the NetBox `upgrade.sh` install the plugin again.

### Check it

The worker runs the first update right after it starts. **OS support → Systems** in the menu then shows the dates.

### When the data changes

- **Dates** are downloaded once a day by the worker, not when you open the page.
- **Status and days left** are counted each time you open the page or the dashboard.
- A new VM or device shows up at once. If its platform is new too, it stays **Unknown** until the next daily update.

### Updating

Change the version in the install URL, then build the image or run `pip install` again and restart NetBox and the worker. See the [changelog](CHANGELOG.md) for what changed.

### Uninstalling

1. Delete the event rules that use the two event types of the plugin, and the dashboard widget.
2. Remove `netbox_eol` from `PLUGINS` and the plugin from the image or `local_requirements.txt`, then restart.
3. Optionally delete the custom fields `support_until`, `support_source` and `support_notified`. This deletes the dates too.

## Dashboard widget

On the home page choose **Unlock Dashboard → Add Widget → OS support**.

<p align="center">
  <img src="docs/widget.png" alt="Dashboard widget with systems whose support has ended or ends soon" width="596">
</p>

## Configuration

Optional, next to `PLUGINS`:

```python
PLUGINS_CONFIG = {
    "netbox_eol": {
        "warn_days": 180,
    },
}
```

| Setting | Default | Description |
| --- | --- | --- |
| `warn_days` | `180` | How many days before the end of support a system is shown as **Ends soon** |

Custom fields the plugin creates:

| Field | On | Description |
| --- | --- | --- |
| `support_until` | Platform | Last day of support |
| `support_source` | Platform | Where the date comes from, empty when you entered it |
| `support_notified` | VM, device | Hidden, what was already sent to webhooks |

### Your own dates

Edit the platform, enter **Supported until** and clear **Support source**. The daily update then leaves that platform alone.

## Webhooks

The plugin adds two event types to the NetBox event rules: **OS support ends soon** and **OS support ended**.

1. **Operations → Webhooks → Add**: the URL, and a secret if the receiver checks the `X-Hook-Signature` header (HMAC-SHA512 of the body).
2. **Operations → Event Rules → Add**: object types *Virtual Machine* and *Device*, the two event types, action *Webhook*.

The next daily update sends one request for every active system already in that state. A system is sent again only when its state changes.

<details>
<summary>Example of the request body</summary>

```json
{
  "event": "eol_support_ended",
  "timestamp": "2026-12-30T13:00:00+00:00",
  "object_type": "virtualization.virtualmachine",
  "data": {
    "id": 12,
    "name": "mail-01",
    "type": "VM",
    "url": "/virtualization/virtual-machines/12/",
    "place": "cluster-b",
    "system": "Ubuntu 20.04.6 LTS",
    "verified": true,
    "status": "ended",
    "supported_until": "2025-05-31",
    "days_left": -578
  }
}
```

`verified` is `false` when the system is only the type picked for the VM in the hypervisor. A body template set on the webhook replaces this body.

</details>

## How platforms are matched

By the name of the platform:

| System | Example of a name |
| --- | --- |
| Ubuntu | `Ubuntu 22.04.5 LTS` |
| Debian | `Debian GNU/Linux 12 (bookworm)` |
| CentOS | `CentOS Linux release 8.3.2011` |
| Red Hat Enterprise Linux | `Red Hat Enterprise Linux 7 (64-bit)` |
| Oracle Linux | `Oracle Linux 7 (64-bit)` |
| FreeBSD | `FreeBSD 12.3-STABLE` |
| Proxmox VE | `Proxmox VE 9` |
| VMware ESXi | `VMware ESXi 8.0.3` |
| VMware Photon OS | `VMware Photon OS 3.0` |
| Windows Server | `Windows Server 2022 Standard` |

- A name that doesn't tell one release, such as `CentOS 4/5/6 (64-bit)`, stays **Unknown**.
- Windows 10 and 11 stay **Unknown**. Their support depends on the version, such as 24H2, which isn't in the name.
- Proxmox VE hosts often have no platform after a sync. Set it by hand, for example `Proxmox VE 9`.
- A name ending in `(64-bit)` or `(32-bit)` is the type picked for the VM in the hypervisor. The system inside may be different, so it is marked **not verified**.

Devices are matched by their platform too, so it's the support of the system in them. The support of the hardware isn't covered.

The dates mean the free standard support, without paid extensions such as Ubuntu Pro or Windows Server ESU. They are about the whole system: the plugin doesn't know which packages in it need an update.

Another system is one line in [`matching.py`](netbox_eol/matching.py), see [CONTRIBUTING.md](CONTRIBUTING.md).

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Everything is **Unknown** | **Operations → Jobs**, job *OS support dates*. If it isn't there, the worker isn't running. If it failed, the worker can't reach endoflife.date. |
| One system is **Unknown** | Whether it has a platform and its name matches [the table](#how-platforms-are-matched). |
| No webhook | Whether the event rule is enabled and has the right object types. A new rule is used at the next daily update. |

## Contributing

Issues and pull requests are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems as described in [SECURITY.md](SECURITY.md).

## License

[Apache 2.0](LICENSE). The dates are from [endoflife.date](https://endoflife.date), a community project.
