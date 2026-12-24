from enigma import getDesktop

from Screens.Screen import Screen

HD_WIDTH = 1280
FHD_WIDTH = 1920


def desktopWidth():
	return max(HD_WIDTH, getDesktop(0).size().width())  # Not stored: the skin can be changed without a restart.


def scale(*values, base=HD_WIDTH):
	# Sizes are drawn for a desktop of the width "base": the same screen fits HD, FHD, WQHD and UHD.
	return tuple(value * desktopWidth() // base for value in values)


def area(*values):
	x, y, width, height = scale(*values)
	return f'position="{x},{y}" size="{width},{height}"'


class ScaledScreen(Screen):
	"""A screen with its own skin, that is only used when the skin of the image has none for it."""

	def __init__(self, session):
		Screen.__init__(self, session)
		self.skin = self.buildSkin()

	def buildSkin(self):
		raise NotImplementedError

	def reloadSkin(self):  # The skin was changed while the screen is open.
		self.skin = self.buildSkin()
		self.parsedSkin = None
		Screen.reloadSkin(self)
