import argparse
import gettext
import sys

import gi

gi.require_version("Adw", "1")
gi.require_version("Gio", "2.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gio, GLib

from . import APP_ID, __version__
from .keybinding import remove_keybinding
from .power import ACTION_ORDER, PowerBackend, PowerError, describe
from .window import PowerDialogWindow

_ = gettext.gettext

gettext.bindtextdomain("bakeryos-power-dialog", None)
gettext.textdomain("bakeryos-power-dialog")


class PowerDialogApplication(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self._backend = PowerBackend()
        self._window = None
        self._preselect = "shutdown"
        self.add_main_option(
            "action",
            ord("a"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.STRING,
            _("Preselect an action in the dialog"),
            "ACTION",
        )

    def do_command_line(self, command_line):
        options = command_line.get_options_dict()
        value = options.lookup_value("action", GLib.VariantType.new("s"))
        if value is not None:
            action = value.get_string()
            if action not in ACTION_ORDER:
                print(f"Unknown action: {action}", file=sys.stderr)
                return 2
            self._preselect = action

        self.activate()
        return 0

    def do_activate(self):
        if self._window is None:
            self._window = PowerDialogWindow(
                application=self,
                backend=self._backend,
                preselect=self._preselect,
            )
            self._window.connect("destroy", self._on_window_destroy)

        self._window.present()

    def _on_window_destroy(self, _window):
        self._window = None


def build_parser():
    parser = argparse.ArgumentParser(
        prog="bakeryos-power-dialog",
        description=_(
            "Show a power dialog to shut down, restart, suspend, "
            "log out, or lock the session."
        ),
    )
    parser.add_argument(
        "-a",
        "--action",
        choices=ACTION_ORDER,
        default="shutdown",
        help=_("action to preselect in the dialog (default: shutdown)"),
    )
    parser.add_argument(
        "--execute",
        choices=ACTION_ORDER,
        metavar="ACTION",
        help=_("run ACTION immediately without showing the dialog"),
    )
    parser.add_argument(
        "--dry-run",
        "--print-action",
        action="store_true",
        dest="dry_run",
        help=_("print the system call for the selected action and exit"),
    )
    parser.add_argument(
        "--restore-alt-f4",
        "--remove-keybinding",
        action="store_true",
        dest="restore_alt_f4",
        help=_(
            "remove the old Alt+F4 power dialog keybinding and restore "
            "Alt+F4 for closing windows"
        ),
    )
    parser.add_argument(
        "--version", action="store_true", help=_("print the version and exit")
    )
    return parser


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    parser = build_parser()
    args, _unknown = parser.parse_known_args(argv[1:])

    if args.version:
        print(f"bakeryos-power-dialog {__version__}")
        return 0

    if args.restore_alt_f4:
        try:
            lines = remove_keybinding()
        except GLib.Error as error:
            print(error.message, file=sys.stderr)
            return 1
        for line in lines:
            print(line)
        return 0

    if args.dry_run:
        print(describe(args.execute or args.action))
        print(_("Dry run: no power action was requested."), file=sys.stderr)
        return 0

    if args.execute:
        backend = PowerBackend()
        try:
            success, error_message = backend.execute_sync(args.execute)
        except (GLib.Error, PowerError) as error:
            print(getattr(error, "message", str(error)), file=sys.stderr)
            return 1

        if not success:
            print(error_message, file=sys.stderr)
            return 1
        return 0

    app = PowerDialogApplication()
    return app.run(argv)
