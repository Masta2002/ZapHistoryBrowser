from gettext import bindtextdomain, dgettext, gettext

from Components.Language import language
from Tools.Directories import SCOPE_PLUGINS, resolveFilename

PluginLanguageDomain = "ZapHistoryBrowser"
PluginLanguagePath = "Extensions/ZapHistoryBrowser/locale"


def localeInit():
	bindtextdomain(PluginLanguageDomain, resolveFilename(SCOPE_PLUGINS, PluginLanguagePath))


def _(txt):
	translated = dgettext(PluginLanguageDomain, txt)
	return gettext(txt) if translated == txt else translated


localeInit()
language.addCallback(localeInit)

__version__ = "1.2"
