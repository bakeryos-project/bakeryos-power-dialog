py.install_sources(
  [
    'bakeryos_powerdialog/__init__.py',
    'bakeryos_powerdialog/__main__.py',
    'bakeryos_powerdialog/keybinding.py',
    'bakeryos_powerdialog/main.py',
    'bakeryos_powerdialog/power.py',
    'bakeryos_powerdialog/window.py',
  ],
  subdir: 'bakeryos_powerdialog',
  preserve_path: false,
)

launcher_conf = configuration_data()
launcher_conf.set('PYTHON', py.full_path())
launcher_conf.set('MODULEDIR', py.get_install_dir())

configure_file(
  input: 'bakeryos-power-dialog.in',
  output: 'bakeryos-power-dialog',
  configuration: launcher_conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)
