import gettext

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gdk, Gtk

from . import APP_ID
from .power import ACTION_ORDER, ACTIONS

_ = gettext.gettext


class PowerDialogWindow(Gtk.Window):
    def __init__(self, application, backend, preselect="shutdown"):
        super().__init__(application=application)
        self._backend = backend
        self._selected = preselect
        self._busy = False
        self._tiles = {}
        self._available = {}

        self.set_title(_("Shut Down BakeryOS"))
        self.set_modal(True)
        self.set_resizable(False)
        self.set_default_size(520, -1)
        self.set_icon_name(APP_ID)

        self.set_titlebar(Adw.HeaderBar())

        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=18,
            margin_top=24,
            margin_bottom=24,
            margin_start=24,
            margin_end=24,
        )
        self.set_child(content)

        theme = Gtk.IconTheme.get_for_display(self.get_display())
        heading_icon_name = APP_ID if theme.has_icon(APP_ID) else "system-shutdown-symbolic"
        heading_icon = Gtk.Image.new_from_icon_name(heading_icon_name)
        heading_icon.set_pixel_size(48)
        heading_icon.set_halign(Gtk.Align.CENTER)
        content.append(heading_icon)

        heading = Gtk.Label(label=_("What do you want to do?"))
        heading.add_css_class("title-2")
        heading.set_halign(Gtk.Align.CENTER)
        content.append(heading)

        subtitle = Gtk.Label(
            label=_("Choose an action, then confirm. Press Esc to cancel.")
        )
        subtitle.add_css_class("dim-label")
        subtitle.set_halign(Gtk.Align.CENTER)
        content.append(subtitle)

        self._tiles_box = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            homogeneous=True,
            max_children_per_line=3,
            min_children_per_line=3,
            column_spacing=12,
            row_spacing=12,
        )
        content.append(self._tiles_box)
        self._build_tiles()

        self._status = Gtk.Label(label="")
        self._status.add_css_class("dim-label")
        self._status.set_halign(Gtk.Align.CENTER)
        content.append(self._status)

        buttons = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=12,
            halign=Gtk.Align.END,
        )
        content.append(buttons)

        self._cancel_button = Gtk.Button(label=_("Cancel"))
        self._cancel_button.connect("clicked", lambda _button: self.close())
        buttons.append(self._cancel_button)

        self._ok_button = Gtk.Button()
        self._ok_button.add_css_class("suggested-action")
        self._ok_button.connect("clicked", lambda _button: self._confirm())
        buttons.append(self._ok_button)
        self.set_default_widget(self._ok_button)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key_pressed)
        self.add_controller(keys)

        self._select(preselect)

    def _build_tiles(self):
        first_button = None

        for key in ACTION_ORDER:
            info = ACTIONS[key]
            available = self._backend.can(key)
            self._available[key] = available

            if key in ("hibernate", "logout", "lock") and not available:
                continue

            button = Gtk.ToggleButton()
            button.set_size_request(128, 88)
            button.set_hexpand(True)

            if first_button is None:
                first_button = button
            else:
                button.set_group(first_button)

            tile_content = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL, spacing=8
            )
            tile_content.set_valign(Gtk.Align.CENTER)

            icon = Gtk.Image.new_from_icon_name(info.icon)
            icon.set_pixel_size(32)
            icon.set_halign(Gtk.Align.CENTER)
            tile_content.append(icon)

            label = Gtk.Label(label=_(info.label))
            label.set_halign(Gtk.Align.CENTER)
            tile_content.append(label)

            button.set_child(tile_content)
            if not available:
                button.set_sensitive(False)
                button.set_tooltip_text(_("Not available on this system"))

            button.connect("toggled", self._on_tile_toggled, key)
            self._tiles[key] = button
            self._tiles_box.insert(button, -1)

    def _on_tile_toggled(self, button, key):
        if button.get_active():
            self._select(key, update_tile=False)

    def _select(self, key, update_tile=True):
        if key not in self._tiles or not self._available.get(key, False):
            key = next(
                (
                    candidate
                    for candidate in ACTION_ORDER
                    if candidate in self._tiles and self._available.get(candidate)
                ),
                "shutdown",
            )

        self._selected = key
        self._ok_button.set_label(_(ACTIONS[key].label))
        self._status.set_text("")

        if update_tile:
            self._tiles[key].set_active(True)

    def _on_key_pressed(self, _controller, keyval, _keycode, _state):
        if self._busy:
            return False

        if keyval == Gdk.KEY_Escape:
            self.close()
            return True

        keys = list(self._tiles.keys())
        if Gdk.KEY_1 <= keyval <= Gdk.KEY_9:
            index = keyval - Gdk.KEY_1
            if index < len(keys) and self._available.get(keys[index]):
                self._select(keys[index])
                return True

        return False

    def _set_busy(self, busy):
        self._busy = busy
        self.set_deletable(not busy)

        for key, tile in self._tiles.items():
            tile.set_sensitive(not busy and self._available.get(key, False))

        self._cancel_button.set_sensitive(not busy)
        self._ok_button.set_sensitive(not busy)

    def _confirm(self):
        if self._busy or not self._available.get(self._selected, False):
            return

        info = ACTIONS[self._selected]
        self._set_busy(True)
        self._status.set_text(_(info.status))

        def on_done(success, error_message):
            if success:
                self.close()
                return

            self._set_busy(False)
            self._status.set_text("")

            dialog = Adw.AlertDialog.new(
                _("Could not %s") % _(info.label).lower(),
                error_message or _("The system manager did not respond."),
            )
            dialog.add_response("close", _("Close"))
            dialog.set_default_response("close")
            dialog.present(self)

        self._backend.execute_async(self._selected, on_done)
