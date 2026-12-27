project('dicepad',
  version: '0.1.1',
  meson_version: '>= 1.0.0',
  license: 'GPL-3.0-or-later',
)

python = import('python')
gnome = import('gnome')
i18n = import('i18n')

app_id = 'io.github.woidboy.Dicepad'
pkgdatadir = get_option('prefix') / get_option('datadir') / meson.project_name()

subdir('data')
subdir('src')
subdir('po')

gnome.post_install(
  gtk_update_icon_cache: true,
  update_desktop_database: true,
)
