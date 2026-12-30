"""Turn a platform name into a product and release of endoflife.date. No Django here."""
import re

# (pattern, product, release); the first match wins
RULES = [
    (r"Ubuntu (\d+\.\d+)", "ubuntu", "{0}"),
    (r"Debian GNU/Linux (\d+)", "debian", "{0}"),
    (r"VMware ESXi (\d+\.\d+)", "esxi", "{0}"),
    (r"VMware Photon OS (\d+)\.", "photon", "{0}.0"),
    (r"Proxmox VE (\d+)", "proxmox-ve", "{0}"),
    (r"FreeBSD (\d+\.\d+)-(?:RELEASE|STABLE)", "freebsd", "{0}"),
    (r"CentOS (?:Linux )?(?:release )?(\d+)", "centos", "{0}"),
    (r"Red Hat Enterprise Linux (\d+)", "rhel", "{0}"),
    (r"Oracle Linux (\d+)", "oracle-linux", "{0}"),
    # The older ones are listed by service pack, the last one is assumed
    (r"Windows Server 2008 R2", "windows-server", "2008-r2-sp1"),
    (r"Windows Server (2003|2008)\b", "windows-server", "{0}-sp2"),
    (r"Windows Server 2012 R2", "windows-server", "2012-r2"),
    (r"Windows Server (\d{4})\b", "windows-server", "{0}"),
]
PRODUCTS = sorted({product for _, product, _ in RULES})


def match(name):
    """Return (product, release), or None when the name does not tell one release."""
    # "CentOS 4/5/6 (64-bit)" and "2016 or later" name a range, not a release
    if re.search(r"\d/\d|or later", name.replace("GNU/Linux", "GNU Linux")):
        return None
    for pattern, product, release in RULES:
        if found := re.search(pattern, name):
            return product, release.format(*found.groups())
    return None


def is_estimate(name):
    """A name such as "Debian GNU/Linux 9 (64-bit)" is the type picked for the VM, not what runs in it."""
    return bool(re.search(r"\(\d\d-bit\)$", name))
