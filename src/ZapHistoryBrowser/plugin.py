# Zap-History Browser by AliAbdul
# Loaded at the start of enigma2: only the settings and the history itself. The screens are in ui.py.
from ast import literal_eval

from enigma import eServiceReference

from Components.config import ConfigInteger, ConfigSelection, ConfigSet, ConfigSubsection, ConfigYesNo, config
from Components.ParentalControl import parentalControl
from Plugins.Plugin import PluginDescriptor
from Screens.ChannelSelection import ChannelSelection

from . import _


class ConfigHistory(ConfigSet):
	def load(self):
		ConfigSet.load(self)  # Sorts the entries by their text, the history needs the saved order.
		if self.saved_value:
			self.value = literal_eval(self.saved_value)


config.plugins.ZapHistoryConfigurator = ConfigSubsection()
config.plugins.ZapHistoryConfigurator.enable_zap_history = ConfigSelection(default="on", choices=[
	("off", _("disabled")),
	("on", _("enabled")),
	("parental_lock", _("disabled at parental lock"))
])
config.plugins.ZapHistoryConfigurator.maxEntries_zap_history = ConfigInteger(default=20, limits=(1, 60))
config.plugins.ZapHistoryConfigurator.keep_history = ConfigYesNo(default=False)
config.plugins.ZapHistoryConfigurator.duplicates = ConfigSelection(default="service", choices=[
	("all", _("show all")),
	("bouquet", _("once per bouquet")),
	("service", _("only once"))
])
config.plugins.ZapHistoryConfigurator.history_keys = ConfigYesNo(default=False)
config.plugins.ZapHistoryConfigurator.picons = ConfigYesNo(default=False)
config.plugins.ZapHistoryConfigurator.event_text = ConfigSelection(default="title", choices=[
	("title", _("Title")),
	("description", _("Title and description"))
])
config.plugins.ZapHistoryConfigurator.progress = ConfigSelection(default="off", choices=[
	("off", _("disabled")),
	("bar", _("Progress bar")),
	("remaining", _("Remaining time")),
	("time", _("Start and end")),
	("time_remaining", _("Start, end and remaining time"))
])
config.plugins.ZapHistoryConfigurator.e1_like_history = ConfigYesNo(default=False)  # Up to version 1.1, see convertSettings().
config.plugins.ZapHistoryConfigurator.history_tv = ConfigHistory(choices=[])
config.plugins.ZapHistoryConfigurator.history_radio = ConfigHistory(choices=[])


def convertSettings():  # "Enigma1-like history" was one setting for two things.
	settings = config.plugins.ZapHistoryConfigurator
	if settings.e1_like_history.value:
		settings.keep_history.value = True
		settings.duplicates.value = "bouquet"
		settings.e1_like_history.value = False
		settings.save()


convertSettings()


def historyToStrings(history):
	return [[entry.toString() for entry in item] for item in history]


def getHistories(servicelist):
	# OpenViX and OpenBh have one history for TV and radio, the others keep two.
	return getattr(servicelist, "history_tv", servicelist.history), getattr(servicelist, "history_radio", [])


def isSameEntry(first, second):
	if config.plugins.ZapHistoryConfigurator.duplicates.value == "service":
		return first[-1] == second[-1]
	return first == second  # With the path of the bouquet.


def appendEntry(history, entry):
	if config.plugins.ZapHistoryConfigurator.duplicates.value != "all":
		history[:] = [item for item in history if not isSameEntry(item, entry)]
	history.append(entry)


def saveHistory(servicelist):
	settings = config.plugins.ZapHistoryConfigurator
	if settings.keep_history.value:
		historyTV, historyRadio = getHistories(servicelist)
		settings.history_tv.value = historyToStrings(historyTV)
		settings.history_radio.value = historyToStrings(historyRadio)
		settings.history_tv.save()
		settings.history_radio.save()


def addToHistory(instance, ref):
	settings = config.plugins.ZapHistoryConfigurator
	if settings.enable_zap_history.value == "off":
		return
	if settings.enable_zap_history.value == "parental_lock" and config.ParentalControl.servicepinactive.value and parentalControl.getProtectionLevel(ref.toCompareString()) != -1:
		return
	if instance.servicePath is not None:
		tmp = instance.servicePath[:]
		tmp.append(ref)
		# TV and radio share history_pos: after a change to the other list it is no position of this one.
		if getattr(instance, "zapHistoryLastUsed", None) is instance.history:
			del instance.history[instance.history_pos + 1:]
		instance.zapHistoryLastUsed = instance.history
		appendEntry(instance.history, tmp)
		del instance.history[:-settings.maxEntries_zap_history.value]  # More than one entry when the maximum was lowered.
		instance.history_pos = len(instance.history) - 1
		saveHistory(instance)


ChannelSelection.addToHistory = addToHistory


baseInit = ChannelSelection.__init__


def newInit(self, session):
	baseInit(self, session)
	settings = config.plugins.ZapHistoryConfigurator
	if settings.keep_history.value:
		for history, saved in zip(getHistories(self), (settings.history_tv.value, settings.history_radio.value)):
			history.extend([eServiceReference(ref) for ref in item] for item in saved)
		self.history_pos = max(0, len(self.history) - 1)  # The newest entry.


ChannelSelection.__init__ = newInit


baseHistoryZap = getattr(ChannelSelection, "historyZap", None)  # teamblue has no list on the keys < and >.


def historyZap(self, direction):
	if not config.plugins.ZapHistoryConfigurator.history_keys.value:
		baseHistoryZap(self, direction)
	elif self.history:
		from .ui import ZapHistoryBrowser
		self.session.open(ZapHistoryBrowser, self, direction)


if baseHistoryZap:
	ChannelSelection.historyZap = historyZap


def main(session, servicelist=None, **kwargs):
	from .ui import ZapHistoryBrowser  # Only loaded when the plugin is opened, not at the start of enigma2.
	if servicelist is None:  # The plugin menu does not pass the channel list.
		from Screens.InfoBar import InfoBar
		servicelist = getattr(InfoBar.instance, "servicelist", None)
	if servicelist:
		session.open(ZapHistoryBrowser, servicelist)


def Plugins(**kwargs):
	return [
		PluginDescriptor(name=_("Zap-History Browser"), where=PluginDescriptor.WHERE_EXTENSIONSMENU, fnc=main),
		PluginDescriptor(name=_("Zap-History Browser"), description=_("Shows the services you zapped to"), where=PluginDescriptor.WHERE_PLUGINMENU, icon="plugin.png", fnc=main)
	]
