from re import search
from setuptools import setup
import setup_translate

pkg = 'Extensions.ZapHistoryBrowser'
with open('ZapHistoryBrowser/__init__.py', encoding='utf-8') as f:
    version = search(r'__version__ = "([^"]+)"', f.read()).group(1)  # The version is only kept there.

setup(name='enigma2-plugin-extensions-zaphistorybrowser',
      version=version,
      description="Shows a list containing the zapping-history and allows user to zap to the entries or to modify them",
      package_dir={pkg: 'ZapHistoryBrowser'},
      packages=[pkg],
      package_data={pkg: ["*.png", "*.xml", "locale/*/LC_MESSAGES/*.mo", "*.info", "*.txt"]},
      cmdclass=setup_translate.cmdclass,  # for translation
      )
