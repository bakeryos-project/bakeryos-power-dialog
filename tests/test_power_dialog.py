import unittest

from bakeryos_powerdialog.keybinding import (
    ALT_F4,
    CUSTOM_PATH,
    SUPER_Q,
    remove_from_list,
    restore_close_binding,
)
from bakeryos_powerdialog.power import (
    ACTION_ORDER,
    ACTIONS,
    PowerError,
    describe,
    get_action,
)


class ActionTest(unittest.TestCase):
    def test_order_starts_with_windows_defaults(self):
        self.assertEqual(
            ACTION_ORDER,
            ["shutdown", "restart", "suspend", "hibernate", "logout", "lock"],
        )
        self.assertEqual(set(ACTIONS), set(ACTION_ORDER))

    def test_every_action_has_a_label_and_icon(self):
        for info in ACTIONS.values():
            self.assertTrue(info.label)
            self.assertTrue(info.icon)
            self.assertTrue(info.status)

    def test_unknown_action_is_rejected(self):
        with self.assertRaises(PowerError):
            get_action("explode")

    def test_describe_logind_actions(self):
        self.assertEqual(
            describe("shutdown"),
            "org.freedesktop.login1.Manager.PowerOff(interactive=false)",
        )
        self.assertEqual(
            describe("restart", interactive=True),
            "org.freedesktop.login1.Manager.Reboot(interactive=true)",
        )
        self.assertIn("CanPowerOff", ACTIONS["shutdown"].can_method)

    def test_describe_session_actions(self):
        self.assertEqual(
            describe("logout"), "org.gnome.SessionManager.Logout(mode=1)"
        )
        self.assertEqual(describe("lock"), "org.gnome.ScreenSaver.Lock()")


class KeybindingListTest(unittest.TestCase):
    def test_remove_from_list_keeps_other_bindings(self):
        other = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/other/"
        self.assertEqual(remove_from_list([CUSTOM_PATH, other], CUSTOM_PATH), [other])
        self.assertEqual(remove_from_list([other], CUSTOM_PATH), [other])

    def test_restore_close_binding_puts_alt_f4_back(self):
        self.assertEqual(restore_close_binding([SUPER_Q]), [ALT_F4])
        self.assertEqual(
            restore_close_binding(["<Super>x", SUPER_Q]), ["<Super>x", ALT_F4]
        )

    def test_restore_close_binding_leaves_restored_close_alone(self):
        self.assertEqual(restore_close_binding([ALT_F4]), [ALT_F4])
        self.assertEqual(restore_close_binding([]), [])


if __name__ == "__main__":
    unittest.main()
