import gettext

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio

_ = gettext.gettext

CUSTOM_PATH = (
    "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/"
    "bakeryos-power-dialog/"
)
MEDIA_KEYS_SCHEMA = "org.gnome.settings-daemon.plugins.media-keys"
CUSTOM_KEYBINDING_SCHEMA = (
    "org.gnome.settings-daemon.plugins.media-keys.custom-keybinding"
)
WM_KEYBINDINGS_SCHEMA = "org.gnome.desktop.wm.keybindings"

ALT_F4 = "<Alt>F4"
SUPER_Q = "<Super>q"
COMMAND = "bakeryos-power-dialog"


def remove_from_list(values, path):
    return [value for value in values if value != path]


def restore_close_binding(close):
    result = list(close)
    if SUPER_Q in result and ALT_F4 not in result:
        result[result.index(SUPER_Q)] = ALT_F4
    return result


def remove_keybinding():
    media_keys = Gio.Settings.new(MEDIA_KEYS_SCHEMA)
    custom = Gio.Settings.new_with_path(CUSTOM_KEYBINDING_SCHEMA, CUSTOM_PATH)

    if custom.get_string("command") not in ("", COMMAND):
        return [
            _(
                "The existing Alt+F4 keybinding was not created by "
                "BakeryOS Power Dialog and was left unchanged."
            )
        ]

    custom.set_string("binding", "")
    media_keys.set_strv(
        "custom-keybindings",
        remove_from_list(media_keys.get_strv("custom-keybindings"), CUSTOM_PATH),
    )

    wm = Gio.Settings.new(WM_KEYBINDINGS_SCHEMA)
    wm.set_strv("close", restore_close_binding(wm.get_strv("close")))

    return [
        _("Removed the BakeryOS Power Dialog Alt+F4 keybinding."),
        _("Alt+F4 restored for closing windows."),
    ]
