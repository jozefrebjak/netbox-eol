# netbox-eol

NetBox plugin that shows how long the operating systems of your VMs and devices are supported.

- Once a day it downloads the public dates from [endoflife.date](https://endoflife.date) and stores them on the platforms. Nothing from NetBox is sent there.
- **OS support** in the menu lists every VM and device, those with the least support left first.
- The dashboard widget **OS support** shows the running systems whose support has ended or ends soon.

It adds no database tables, only two custom fields on platforms: `support_until` and `support_source`.

## Install

Requires NetBox 4.7.

```shell
pip install https://github.com/jozefrebjak/netbox-eol/archive/refs/tags/v0.1.0.tar.gz
```

```python
PLUGINS = ["netbox_eol"]

# optional
PLUGINS_CONFIG = {"netbox_eol": {"warn_days": 180}}
```

Restart NetBox and its worker. The worker runs the first update right after it starts.

## How platforms are matched

By name: `Ubuntu 22.04.5 LTS`, `Debian GNU/Linux 12 (bookworm)`, `VMware ESXi 6.5.0`, `Proxmox VE 9`, and FreeBSD, CentOS, RHEL, Oracle Linux and Photon OS. The rules are in `netbox_eol/matching.py`.

- A name that does not tell one release, such as `CentOS 4/5/6 (64-bit)`, stays **Unknown**.
- A name ending in `(64-bit)` is only the type picked for the VM in the hypervisor, so it is marked **not verified**.
- To set a date by hand, edit the platform, enter the date and clear the source. The plugin then leaves it alone.

The dates mean the free standard support, without paid extensions such as Ubuntu Pro.

## Tests

```shell
python3 tests/test_matching.py
```
