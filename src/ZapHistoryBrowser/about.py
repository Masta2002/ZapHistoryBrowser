from Components.ActionMap import HelpableActionMap
from Components.ScrollLabel import ScrollLabel
from Components.Sources.StaticText import StaticText
from Screens.HelpMenu import HelpableScreen

from . import _, __version__
from .layout import ScaledScreen, area, scale


class ZapHistoryAbout(ScaledScreen, HelpableScreen):
	"""Version, license and authors, looks like the information screens of the skin."""

	def __init__(self, session):
		ScaledScreen.__init__(self, session)
		HelpableScreen.__init__(self)
		self.skinName = ["ZapHistoryAbout", "Information"]
		self.setTitle(_("About Zap-History Browser"))
		if hasattr(self, "setImage"):  # not in openHDF
			self.setImage("ZapHistoryBrowser", "setup")
		self["key_red"] = StaticText(_("Close"))
		self["information"] = ScrollLabel(self.information())
		self["actions"] = HelpableActionMap(self, ["OkCancelActions", "ColorActions", "DirectionActions"], {
			"ok": (self.close, _("Close")),
			"cancel": (self.close, _("Close")),
			"red": (self.close, _("Close")),
			"up": (self["information"].pageUp, _("Move up a screen")),
			"down": (self["information"].pageDown, _("Move down a screen")),
			"left": (self["information"].pageUp, _("Move up a screen")),
			"right": (self["information"].pageDown, _("Move down a screen"))
		})

	def buildSkin(self):
		width, height, font, column = scale(860, 440, 20, 200)
		return f"""
	<screen name="ZapHistoryAbout" position="center,center" size="{width},{height}">
		<widget name="information" {area(10, 10, 840, 370)} font="Regular;{font}" split="1" colposition="{column}" dividechar="|" />
		<widget source="key_red" render="Label" {area(10, 394, 180, 36)} font="Regular;{font}" valign="center" halign="center" backgroundColor="#009f1313" foregroundColor="#00ffffff" />
	</screen>"""

	def information(self):
		def line(title, text):
			return f"{title}:|{text}"

		return "\n".join([
			_("Shows the services you zapped to"),
			"",
			line(_("Version"), __version__),
			line(_("License"), "Creative Commons BY-NC-SA 3.0"),
			"",
			line(_("Author"), "AliAbdul (Nabil Hanna)"),
			line(_("Contributors"), "Moritz Venn, arn354, oerlgrey, jbleyel,"),
			"|atvcaptain, Masta2002",
			"",
			line(_("Source code"), "github.com/oe-alliance-plugins/ZapHistoryBrowser")
		])
