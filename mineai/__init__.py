"""MineAI Modpack Translator — modular localization tool for Minecraft."""

VERSION = (10, 0, 0, 183)
__version__ = ".".join(map(str, VERSION[:3])) + " - BETAv18.3"

from mineai.pilot_v2_bootstrap import install_pilot_v2

install_pilot_v2()
