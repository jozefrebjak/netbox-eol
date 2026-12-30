from netbox.plugins import PluginConfig


class EolConfig(PluginConfig):
    name = "netbox_eol"
    verbose_name = "OS support"
    description = "How long the operating systems of VMs and devices are supported"
    version = "0.1.0"
    base_url = "eol"
    min_version = "4.7.0"
    max_version = "4.7.99"
    default_settings = {"warn_days": 180}

    def ready(self):
        super().ready()
        from . import jobs, widgets  # noqa: F401  (registers the daily job and the widget)


config = EolConfig
