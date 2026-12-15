# BakeryOS Power Dialog

A small GTK4/libadwaita dialog for BakeryOS, written in Python, in the
style of the Windows Alt+F4 shutdown window: a centered window asks what
you want the computer to do, you pick an action, press the confirm button
(or Enter), and the action is sent to the system over D-Bus. Esc cancels.

## Build and run

```bash
meson setup build
meson compile -C build
meson test -C build
./build/src/bakeryos-power-dialog
```

To install it on the system:

```bash
meson install -C build
```

## Command line

```text
bakeryos-power-dialog [--action ACTION]
bakeryos-power-dialog --execute ACTION
bakeryos-power-dialog --dry-run --action ACTION
bakeryos-power-dialog --restore-alt-f4
bakeryos-power-dialog --version
```

`ACTION` is one of `shutdown`, `restart`, `suspend`, `hibernate`,
`logout`, `lock`. `--action` only preselects a tile in the dialog.
`--execute` skips the dialog and requests the action immediately; it is
meant for scripts, and `--dry-run` prints the D-Bus call it would make
without requesting anything.

Keyboard in the dialog: arrow keys/tab to move between tiles, Enter to
confirm the selected action, Esc to cancel, and keys 1-6 to select a
tile directly.

## License

This project is released under the GNU GPL v3.0 or later.
