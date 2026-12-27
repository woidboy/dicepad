conf = configuration_data()
conf.set('PYTHON', python.find_installation('python3').full_path())
conf.set('VERSION', meson.project_version())
conf.set('pkgdatadir', pkgdatadir)
conf.set('localedir', get_option('prefix') / get_option('localedir'))

configure_file(
  input: 'dicepad.in',
  output: 'dicepad',
  configuration: conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)

install_data(
  'dicepad/__init__.py',
  'dicepad/game.py',
  'dicepad/main.py',
  'dicepad/window.py',
  'dicepad/style.css',
  install_dir: pkgdatadir / 'dicepad',
)
