from netbox.plugins import PluginMenu, PluginMenuItem

menu = PluginMenu(
    label="OS support",
    icon_class="mdi mdi-calendar-alert",
    groups=(
        ("Support", (PluginMenuItem(link="plugins:netbox_eol:support", link_text="Systems", auth_required=True),)),
    ),
)
