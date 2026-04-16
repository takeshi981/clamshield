pkgdatadir = get_option('prefix') / get_option('datadir') / meson.project_name()
moduledir = pkgdatadir / 'clamshield'
gnome = import('gnome')



python = import('python')

conf = configuration_data()
conf.set('PYTHON', python.find_installation('python3').full_path())
conf.set('VERSION', meson.project_version())
conf.set('localedir', get_option('prefix') / get_option('localedir'))
conf.set('pkgdatadir', pkgdatadir)

configure_file(
  input: 'clamshield.in',
  output: 'clamshield',
  configuration: conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x'
)

clamshield_sources = [
  '__init__.py',
  'main.py',
  'window.py',
  'preferences.py',
  'scanner.py',
  'logs.py',
  'update.py',
  'whitelist_ui.py',
  'whitelist.py',
  'quarantine.py',
  'quarantine_ui.py',
  'check_logs.py',
  'infected_summary.py',


]

install_data(clamshield_sources, install_dir: moduledir)








