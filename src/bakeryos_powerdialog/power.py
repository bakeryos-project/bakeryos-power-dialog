import gettext
from dataclasses import dataclass

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

_ = gettext.gettext

LOGIN1_NAME = "org.freedesktop.login1"
LOGIN1_PATH = "/org/freedesktop/login1"
LOGIN1_INTERFACE = "org.freedesktop.login1.Manager"

SESSION_NAME = "org.gnome.SessionManager"
SESSION_PATH = "/org/gnome/SessionManager"
SESSION_INTERFACE = "org.gnome.SessionManager"

SCREENSAVER_NAME = "org.gnome.ScreenSaver"
SCREENSAVER_PATH = "/org/gnome/ScreenSaver"
SCREENSAVER_INTERFACE = "org.gnome.ScreenSaver"

BUS_TIMEOUT_MS = 3000


class PowerError(Exception):
    pass


@dataclass(frozen=True)
class ActionInfo:
    key: str
    label: str
    icon: str
    status: str
    login_method: str | None = None
    can_method: str | None = None


ACTIONS = {
    "shutdown": ActionInfo(
        key="shutdown",
        label="Shut Down",
        icon="system-shutdown-symbolic",
        status="Shutting down...",
        login_method="PowerOff",
        can_method="CanPowerOff",
    ),
    "restart": ActionInfo(
        key="restart",
        label="Restart",
        icon="system-reboot-symbolic",
        status="Restarting...",
        login_method="Reboot",
        can_method="CanReboot",
    ),
    "suspend": ActionInfo(
        key="suspend",
        label="Suspend",
        icon="weather-clear-night-symbolic",
        status="Suspending...",
        login_method="Suspend",
        can_method="CanSuspend",
    ),
    "hibernate": ActionInfo(
        key="hibernate",
        label="Hibernate",
        icon="weather-few-clouds-night-symbolic",
        status="Hibernating...",
        login_method="Hibernate",
        can_method="CanHibernate",
    ),
    "logout": ActionInfo(
        key="logout",
        label="Log Out",
        icon="system-log-out-symbolic",
        status="Logging out...",
    ),
    "lock": ActionInfo(
        key="lock",
        label="Lock Screen",
        icon="system-lock-screen-symbolic",
        status="Locking screen...",
    ),
}

ACTION_ORDER = ["shutdown", "restart", "suspend", "hibernate", "logout", "lock"]


def get_action(key):
    try:
        return ACTIONS[key]
    except KeyError:
        raise PowerError(f"Unknown power action: {key}") from None


def describe(key, interactive=False):
    get_action(key)
    flag = "true" if interactive else "false"
    if key in ("shutdown", "restart", "suspend", "hibernate"):
        return f"{LOGIN1_INTERFACE}.{ACTIONS[key].login_method}(interactive={flag})"
    if key == "logout":
        return f"{SESSION_INTERFACE}.Logout(mode=1)"
    return f"{SCREENSAVER_INTERFACE}.Lock()"


def _proxy(bus_type, name, path, interface):
    return Gio.DBusProxy.new_for_bus_sync(
        bus_type, Gio.DBusProxyFlags.NONE, None, name, path, interface, None
    )


def _has_owner(name):
    try:
        proxy = _proxy(
            Gio.BusType.SESSION,
            "org.freedesktop.DBus",
            "/org/freedesktop/DBus",
            "org.freedesktop.DBus",
        )
        result = proxy.call_sync(
            "NameHasOwner",
            GLib.Variant("(s)", (name,)),
            Gio.DBusCallFlags.NONE,
            BUS_TIMEOUT_MS,
            None,
        )
        return bool(result.unpack()[0])
    except GLib.Error:
        return False


class PowerBackend:
    def __init__(self):
        self._availability = {}

    def can(self, key):
        get_action(key)
        if key in self._availability:
            return self._availability[key]

        if key == "logout":
            result = _has_owner(SESSION_NAME)
        elif key == "lock":
            result = _has_owner(SCREENSAVER_NAME)
        else:
            result = self._can_logind(key)

        self._availability[key] = result
        return result

    def _can_logind(self, key):
        try:
            proxy = _proxy(
                Gio.BusType.SYSTEM, LOGIN1_NAME, LOGIN1_PATH, LOGIN1_INTERFACE
            )
            result = proxy.call_sync(
                ACTIONS[key].can_method,
                None,
                Gio.DBusCallFlags.NONE,
                BUS_TIMEOUT_MS,
                None,
            )
            return result.unpack()[0] != "no"
        except GLib.Error:
            return key != "hibernate"

    def execute_async(self, key, callback):
        get_action(key)

        if key == "logout":
            self._call_async(
                Gio.BusType.SESSION,
                SESSION_NAME,
                SESSION_PATH,
                SESSION_INTERFACE,
                "Logout",
                GLib.Variant("(u)", (1,)),
                callback,
            )
            return

        if key == "lock":
            self._call_async(
                Gio.BusType.SESSION,
                SCREENSAVER_NAME,
                SCREENSAVER_PATH,
                SCREENSAVER_INTERFACE,
                "Lock",
                None,
                callback,
            )
            return

        try:
            proxy = _proxy(
                Gio.BusType.SYSTEM, LOGIN1_NAME, LOGIN1_PATH, LOGIN1_INTERFACE
            )
        except GLib.Error as error:
            callback(False, error.message)
            return

        def attempt(interactive):
            proxy.call(
                ACTIONS[key].login_method,
                GLib.Variant("(b)", (interactive,)),
                Gio.DBusCallFlags.NONE,
                -1,
                None,
                on_result,
                interactive,
            )

        def on_result(proxy, result, interactive):
            try:
                proxy.call_finish(result)
            except GLib.Error as error:
                if not interactive:
                    attempt(True)
                    return
                callback(False, error.message)
                return
            callback(True, None)

        attempt(False)

    def _call_async(self, bus_type, name, path, interface, method, params, callback):
        try:
            proxy = _proxy(bus_type, name, path, interface)
        except GLib.Error as error:
            callback(False, error.message)
            return

        def on_result(proxy, result, _user_data):
            try:
                proxy.call_finish(result)
            except GLib.Error as error:
                callback(False, error.message)
                return
            callback(True, None)

        proxy.call(method, params, Gio.DBusCallFlags.NONE, -1, None, on_result, None)

    def execute_sync(self, key):
        get_action(key)

        if key == "logout":
            proxy = _proxy(
                Gio.BusType.SESSION, SESSION_NAME, SESSION_PATH, SESSION_INTERFACE
            )
            proxy.call_sync(
                "Logout",
                GLib.Variant("(u)", (1,)),
                Gio.DBusCallFlags.NONE,
                -1,
                None,
            )
            return True, None

        if key == "lock":
            proxy = _proxy(
                Gio.BusType.SESSION,
                SCREENSAVER_NAME,
                SCREENSAVER_PATH,
                SCREENSAVER_INTERFACE,
            )
            proxy.call_sync("Lock", None, Gio.DBusCallFlags.NONE, -1, None)
            return True, None

        proxy = _proxy(
            Gio.BusType.SYSTEM, LOGIN1_NAME, LOGIN1_PATH, LOGIN1_INTERFACE
        )
        try:
            proxy.call_sync(
                ACTIONS[key].login_method,
                GLib.Variant("(b)", (False,)),
                Gio.DBusCallFlags.NONE,
                -1,
                None,
            )
            return True, None
        except GLib.Error:
            pass

        try:
            proxy.call_sync(
                ACTIONS[key].login_method,
                GLib.Variant("(b)", (True,)),
                Gio.DBusCallFlags.NONE,
                -1,
                None,
            )
            return True, None
        except GLib.Error as error:
            return False, error.message
