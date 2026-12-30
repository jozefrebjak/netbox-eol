import unittest

from netbox_eol import matching as m


class Matching(unittest.TestCase):
    def test_release(self):
        for name, want in {
            "Ubuntu 22.04.5 LTS": ("ubuntu", "22.04"),
            "Ubuntu 22.04 LTS": ("ubuntu", "22.04"),
            "Debian GNU/Linux 13 (trixie)": ("debian", "13"),
            "Debian GNU/Linux 9 (64-bit)": ("debian", "9"),
            "Linux 6.1.0-10-amd64 Debian GNU/Linux 12 (bookworm) Debian GNU/Linux 12 12 (bookworm)": ("debian", "12"),
            "Linux 4.18.0-240.1.1.el8_3.x86_64 CentOS Linux release 8.3.2011": ("centos", "8"),
            "VMware ESXi 6.5.0": ("esxi", "6.5"),
            "VMware Photon OS 3.0": ("photon", "3.0"),
            "CentOS 7 (64-bit)": ("centos", "7"),
            "FreeBSD 14.3-RELEASE-p10": ("freebsd", "14.3"),
            "Windows Server 2022 Standard": ("windows-server", "2022"),
            "Microsoft Windows Server 2012 (64-bit)": ("windows-server", "2012"),
            "Windows Server 2012 R2 Standard": ("windows-server", "2012-r2"),
            "Microsoft Windows Server 2008 R2 (64-bit)": ("windows-server", "2008-r2-sp1"),
            "Windows Server 2008 Standard": ("windows-server", "2008-sp2"),
        }.items():
            self.assertEqual(m.match(name), want, name)

    def test_no_single_release(self):
        for name in (
            "CentOS 4/5/6 (64-bit)",
            "Oracle Linux 4/5/6 (32-bit)",
            "Microsoft Windows Server 2016 or later (64-bit)",
            "Other 3.x or later Linux (64-bit)",
            "Microsoft Windows 10 (64-bit)",
            "FreeBSD (64-bit)",
            "Ubuntu Linux (64-bit)",
            "Linux",
            "VMware ESXi",
        ):
            self.assertIsNone(m.match(name), name)

    def test_estimate(self):
        self.assertTrue(m.is_estimate("Debian GNU/Linux 9 (64-bit)"))
        self.assertFalse(m.is_estimate("Debian GNU/Linux 13 (trixie)"))
