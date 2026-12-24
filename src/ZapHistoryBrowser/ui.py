from time import localtime, strftime, time

from enigma import BT_KEEP_ASPECT_RATIO, BT_SCALE, RT_HALIGN_RIGHT, RT_VALIGN_CENTER, eListboxPythonMultiContent, eServiceCenter, gFont

from Components.ActionMap import HelpableActionMap
from Components.config import config
from Components.Label import Label
from Components.MenuList import MenuList
from Components.MultiContent import MultiContentEntryPixmapAlphaBlend, MultiContentEntryProgress, MultiContentEntryText
from Components.Renderer.Picon import getPiconName
from Screens.EventView import EventViewSimple
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.ParentalControlSetup import ProtectedScreen
from Screens.Setup import Setup
from ServiceReference import ServiceReference
from skin import parameters
from Tools.LoadPixmap import LoadPixmap

from . import _
from .layout import FHD_WIDTH, HD_WIDTH, ScaledScreen, area, desktopWidth, scale
from .plugin import appendEntry, baseHistoryZap, getHistories, isSameEntry, saveHistory


class ZapHistorySetup(Setup):
	def __init__(self, session):
		self.hasHistoryKeys = bool(baseHistoryZap)  # For the condition in setup.xml.
		Setup.__init__(self, session, "zaphistorybrowser", plugin="Extensions/ZapHistoryBrowser", PluginLanguageDomain="ZapHistoryBrowser")

	def isProtected(self):
		return False  # The browser has already asked for the PIN.

	def keySave(self):
		settings = config.plugins.ZapHistoryConfigurator
		if settings.keep_history.isChanged() or settings.duplicates.isChanged():
			from Screens.InfoBar import InfoBar
			servicelist = getattr(InfoBar.instance, "servicelist", None)
			if servicelist:  # Use the settings for the entries that are already in the history.
				self.removeDuplicates(servicelist)
				saveHistory(servicelist)
			if not settings.keep_history.value:
				for saved in (settings.history_tv, settings.history_radio):
					saved.value = []
					saved.save()
		Setup.keySave(self)

	def removeDuplicates(self, servicelist):
		history = servicelist.history
		current = history[servicelist.history_pos] if servicelist.history_pos < len(history) else None
		for entries in getHistories(servicelist):
			for entry in entries[:]:
				appendEntry(entries, entry)
		if current:
			servicelist.history_pos = next(pos for pos, entry in enumerate(history) if isSameEntry(entry, current))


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
		self.itemHeight = itemHeight
		self.picons = {}  # SVG picons are loaded in the size of the row.

	def buildEntry(self, ref, serviceName, event):
		settings = config.plugins.ZapHistoryConfigurator
		x1, y1, w1, h1 = self.serviceArea
		x2, y2, w2, h2 = self.eventArea
		entry = [serviceName]
		margin, column, barHeight, scrollbar = scale(4, 80, 8, 20)
		showTime = settings.progress.value in ("time", "time_remaining")
		if showTime:
			longest = strftime(self.clockStyle(), (2000, 12, 31, 23, 59, 59, 6, 366, 0))
			column = scale((2 * len(longest) + 3) * 10)[0]  # Wider for a clock with AM and PM.
		if settings.picons.value:  # The picon is on the left, the texts move to the right.
			height = self.itemHeight - 2 * margin
			width = height * 5 // 3
			picon = self.loadPicon(ref.toString(), width, height)
			if picon:
				entry.append(MultiContentEntryPixmapAlphaBlend(pos=(margin, margin), size=(width, height), png=picon, flags=BT_SCALE | BT_KEEP_ASPECT_RATIO))
			left = width + 2 * margin
			x1, w1, x2, w2 = x1 + left, w1 - left, x2 + left, w2 - left
		if settings.progress.value != "off":  # A column on the right, the texts end in front of it.
			edge = max(x1 + w1, x2 + w2)
			if self.instance:
				edge = min(edge, self.instance.size().width() - scrollbar)
			x = edge - column
			w1, w2 = min(w1, x - margin - x1), min(w2, x - margin - x2)
			duration = event.getDuration() if event else 0
			if duration > 0:
				passed = max(0, min(int(time()) - event.getBeginTime(), duration))
				if settings.progress.value == "bar":
					entry.append(MultiContentEntryProgress(pos=(x, (self.itemHeight - barHeight) // 2), size=(column, barHeight), percent=passed * 100 // duration, borderWidth=1))
				else:
					lines = []
					if showTime:
						lines.append(self.clock(event.getBeginTime(), duration))
					if settings.progress.value != "time":
						lines.append(_("+%d min") % ((duration - passed + 59) // 60))  # Rounded up: the last minute is shown as 1.
					height = self.itemHeight // len(lines)
					for line, text in enumerate(lines):
						entry.append(MultiContentEntryText(pos=(x, line * height), size=(column, height), font=1, flags=RT_HALIGN_RIGHT | RT_VALIGN_CENTER, text=text))
		entry.append(MultiContentEntryText(pos=(x1, y1), size=(w1, h1), font=0, text=serviceName))
		entry.append(MultiContentEntryText(pos=(x2, y2), size=(w2, h2), font=1, text=self.eventText(event)))
		return entry

	def clockStyle(self):
		usage = getattr(config.usage, "time", None)  # Not in all images.
		return usage.short.value if usage else "%H:%M"

	def clock(self, begin, duration):
		style = self.clockStyle()
		return f"{strftime(style, localtime(begin))} - {strftime(style, localtime(begin + duration))}"

	def eventText(self, event):
		title = event and event.getEventName() or ""
		if title and config.plugins.ZapHistoryConfigurator.event_text.value == "description":
			description = event.getShortDescription() or event.getExtendedDescription() or ""
			description = " ".join(description[:200].split())  # One line, more does not fit.
			if description and description != title:
				return f"{title} - {description}"
		return title

	def loadPicon(self, service, width, height):
		if service not in self.picons:  # Kept as long as the screen is open, the list is built again after every change.
			path = getPiconName(service)
			self.picons[service] = LoadPixmap(path, cached=False, width=width, height=height) if path else None
		return self.picons[service]


class ZapHistoryBrowser(ScaledScreen, HelpableScreen, ProtectedScreen):
	def __init__(self, session, servicelist, direction=None):
		self.direction = direction  # Opened with < (-1) or > (1): the entry before or after the current one is selected.
		ScaledScreen.__init__(self, session)
		HelpableScreen.__init__(self)
		ProtectedScreen.__init__(self)
		self.setTitle(_("Zap-History Browser"))
		self.servicelist = servicelist
		self.serviceHandler = eServiceCenter.getInstance()
		self.allowChanges = direction is None or not config.ParentalControl.setuppinactive.value
		self["list"] = ZapHistoryBrowserList()
		self["key_red"] = Label(_("Clear"))
		self["key_green"] = Label(_("Delete"))
		self["key_yellow"] = Label(_("Zap"))
		self["key_blue"] = Label(_("Config"))
		self["actions"] = HelpableActionMap(self, ["OkCancelActions", "ColorActions", "EPGSelectActions", "MenuActions", "InfobarCueSheetActions"], {
			"ok": (self.zapAndClose, _("Zap to the selected service and close")),
			"cancel": (self.close, _("Close")),
			"red": (self.clear, _("Delete all entries")),
			"green": (self.delete, _("Delete the selected entry")),
			"yellow": (self.zap, _("Zap to the selected service")),
			"blue": (self.openSetup, _("Open the settings")),
			"info": (self.openEvent, _("Show details of the current program")),
			"menu": (self.openAbout, _("About Zap-History Browser")),
			"jumpPreviousMark": (self.selectOlder, _("Select the previous service")),
			"jumpNextMark": (self.selectNewer, _("Select the next service"))
		}, prio=-1)
		self.onLayoutFinish.append(self.buildList)
		if direction is not None:
			self.onLayoutFinish.append(self.selectStart)

	def buildSkin(self):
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

	def reloadSkin(self):
		self["list"].applySizes()
		ScaledScreen.reloadSkin(self)  # Also calls buildList().

	def buildList(self):
		entries = []
		for item in self.servicelist.history:
			ref = item[-1]  # The service is always the last entry, the path before it can have any depth.
			info = self.serviceHandler.info(ref)
			name = ""
			event = None
			if info:
				name = info.getName(ref).replace("\x86", "").replace("\x87", "")  # DVB marks for the short name.
				event = info.getEvent(ref)
			entries.append(self["list"].buildEntry(ref, name or _("N/A"), event))
		entries.reverse()
		self["list"].setList(entries)

	def selectStart(self):
		self.onLayoutFinish.remove(self.selectStart)  # Not again after a change of the skin.
		last = len(self.servicelist.history) - 1
		position = max(0, min(self.servicelist.history_pos + self.direction, last))
		self["list"].moveToIndex(last - position)

	def selectOlder(self):
		self.moveSelection(1)

	def selectNewer(self):
		self.moveSelection(-1)

	def moveSelection(self, step):
		count = len(self.servicelist.history)
		if count:
			self["list"].moveToIndex((self["list"].getSelectionIndex() + step) % count)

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
			self.session.openWithCallback(self.setupClosed, ZapHistorySetup)

	def setupClosed(self, *result):
		self.buildList()

	def openEvent(self):
		if self.servicelist.history:
			ref = self.servicelist.history[self.selectedPosition()][-1]
			info = self.serviceHandler.info(ref)
			event = info and info.getEvent(ref)
			if event:
				self.session.open(EventViewSimple, event, ServiceReference(ref))
			else:
				self.session.open(MessageBox, _("There is no information about the current program."), MessageBox.TYPE_INFO, timeout=5)

	def openAbout(self):
		from .about import ZapHistoryAbout
		self.session.open(ZapHistoryAbout)

	def isProtected(self):  # No question for the PIN with every < and >, changes are not possible then.
		return self.direction is None and config.ParentalControl.setuppinactive.value

	def pinEntered(self, result):
		self.allowChanges = bool(result)
