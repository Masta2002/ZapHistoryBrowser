from enigma import eListboxPythonMultiContent, eServiceCenter, getDesktop, gFont

from Components.ActionMap import ActionMap
from Components.config import config
from Components.Label import Label
from Components.MenuList import MenuList
from Components.MultiContent import MultiContentEntryText
from Screens.ParentalControlSetup import ProtectedScreen
from Screens.Screen import Screen
from Screens.Setup import Setup
from skin import parameters

from . import _
from .plugin import saveHistory

HD_WIDTH = 1280
FHD_WIDTH = 1920


def desktopWidth():
	return max(HD_WIDTH, getDesktop(0).size().width())  # Not stored: the skin can be changed without a restart.


def scale(*values, base=HD_WIDTH):
	# Sizes are drawn for a desktop of the width "base": the same screen fits HD, FHD, WQHD and UHD.
	return tuple(value * desktopWidth() // base for value in values)


def buildSkin():
	def area(*values):
		x, y, width, height = scale(*values)
		return f'position="{x},{y}" size="{width},{height}"'

	width, height, font = scale(560, 440, 20)
	keys = "\n\t\t".join(
		f'<widget name="key_{key}" {area(x, 0, 138, 36)} font="Regular;{font}" valign="center" halign="center" backgroundColor="{color}" foregroundColor="#00ffffff" />'
		for key, x, color in (("red", 1, "#009f1313"), ("green", 141, "#001f771f"), ("yellow", 281, "#00a08500"), ("blue", 421, "#0018188b"))
	)
	return f"""
	<screen name="ZapHistoryBrowser" position="center,center" size="{width},{height}">
		{keys}
		<widget name="list" {area(0, 40, 560, 400)} scrollbarMode="showOnDemand" />
	</screen>"""


class ZapHistorySetup(Setup):
	def __init__(self, session):
		Setup.__init__(self, session, "zaphistorybrowser", plugin="Extensions/ZapHistoryBrowser", PluginLanguageDomain="ZapHistoryBrowser")

	def isProtected(self):
		return False  # The browser has already asked for the PIN.

	def keySave(self):
		if config.plugins.ZapHistoryConfigurator.e1_like_history.isChanged():
			from Screens.InfoBar import InfoBar
			servicelist = getattr(InfoBar.instance, "servicelist", None)
			if servicelist:  # Keep the entries that are already in the history.
				saveHistory(servicelist)
		Setup.keySave(self)


class ZapHistoryBrowserList(MenuList):
	def __init__(self):
		MenuList.__init__(self, [], False, eListboxPythonMultiContent)
		self.applySizes()

	def applySizes(self):
		# Skins use these names of the parameters. The default values for HD are not just the ones for FHD in smaller.
		if desktopWidth() == HD_WIDTH:
			itemHeight, serviceSize, eventSize = 40, 20, 18
			serviceArea, eventArea = (0, 0, 560, 22), (0, 22, 560, 18)
		else:
			itemHeight, serviceSize, eventSize = scale(75, 30, 27, base=FHD_WIDTH)
			serviceArea, eventArea = scale(2, 1, 840, 38, base=FHD_WIDTH), scale(2, 40, 840, 33, base=FHD_WIDTH)
		self.serviceArea = parameters.get("ZapHistoryBrowserServiceName", serviceArea)
		self.eventArea = parameters.get("ZapHistoryBrowserEventName", eventArea)
		self.l.setFont(0, gFont(*parameters.get("ZapHistoryBrowserListFont1", ("Regular", serviceSize))))
		self.l.setFont(1, gFont(*parameters.get("ZapHistoryBrowserListFont2", ("Regular", eventSize))))
		self.l.setItemHeight(itemHeight)

	def buildEntry(self, serviceName, eventName):
		x1, y1, w1, h1 = self.serviceArea
		x2, y2, w2, h2 = self.eventArea
		return [
			serviceName,
			MultiContentEntryText(pos=(x1, y1), size=(w1, h1), font=0, text=serviceName),
			MultiContentEntryText(pos=(x2, y2), size=(w2, h2), font=1, text=eventName)
		]


class ZapHistoryBrowser(Screen, ProtectedScreen):
	def __init__(self, session, servicelist):
		Screen.__init__(self, session)
		ProtectedScreen.__init__(self)
		self.skin = buildSkin()  # Only used when the skin of the image has no screen for the plugin.
		self.setTitle(_("Zap-History Browser"))
		self.servicelist = servicelist
		self.serviceHandler = eServiceCenter.getInstance()
		self.allowChanges = True
		self["list"] = ZapHistoryBrowserList()
		self["key_red"] = Label(_("Clear"))
		self["key_green"] = Label(_("Delete"))
		self["key_yellow"] = Label(_("Zap"))
		self["key_blue"] = Label(_("Config"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"ok": self.zapAndClose,
			"cancel": self.close,
			"red": self.clear,
			"green": self.delete,
			"yellow": self.zap,
			"blue": self.openSetup
		}, prio=-1)
		self.onLayoutFinish.append(self.buildList)

	def reloadSkin(self):  # The skin was changed while the screen is open.
		self.skin = buildSkin()
		self.parsedSkin = None
		self["list"].applySizes()
		Screen.reloadSkin(self)  # Also calls buildList().

	def buildList(self):
		entries = []
		for item in self.servicelist.history:
			ref = item[-1]  # The service is always the last entry, the path before it can have any depth.
			info = self.serviceHandler.info(ref)
			name = ""
			eventName = ""
			if info:
				name = info.getName(ref).replace("\x86", "").replace("\x87", "")  # DVB marks for the short name.
				event = info.getEvent(ref)
				if event:
					eventName = event.getEventName() or ""
			entries.append(self["list"].buildEntry(name or _("N/A"), eventName))
		entries.reverse()
		self["list"].setList(entries)

	def selectedPosition(self):
		return len(self.servicelist.history) - 1 - self["list"].getSelectionIndex()  # The newest entry is on top.

	def zap(self):
		if self.servicelist.history:
			self.servicelist.history_pos = self.selectedPosition()
			self.servicelist.setHistoryPath()

	def clear(self):
		if self.allowChanges:
			del self.servicelist.history[:]
			self.buildList()
			self.servicelist.history_pos = 0
			saveHistory(self.servicelist)

	def delete(self):
		history = self.servicelist.history
		if self.allowChanges and history:
			index = self.selectedPosition()
			del history[index]
			self.buildList()
			# The position must stay inside the list, enigma2 reads history[history_pos] without a check (key 0).
			position = self.servicelist.history_pos
			if index < position:
				position -= 1
			position = max(0, min(position, len(history) - 1))
			current = self.session.nav.getCurrentlyPlayingServiceOrGroup()
			if current and history and history[position][-1] != current:
				position = next((pos for pos, item in enumerate(history) if item[-1] == current), position)
			self.servicelist.history_pos = position
			saveHistory(self.servicelist)

	def zapAndClose(self):
		self.zap()
		self.close()

	def openSetup(self):
		if self.allowChanges:
			self.session.open(ZapHistorySetup)

	def isProtected(self):
		return config.ParentalControl.setuppinactive.value

	def pinEntered(self, result):
		self.allowChanges = bool(result)
