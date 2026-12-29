"""Vaste instellingen en paden."""
import os
from zoneinfo import ZoneInfo

AMS = ZoneInfo("Europe/Amsterdam")
UA = "DichtbijBot/0.2 (+https://github.com/schalkwijktjerk-TW/dichtbij)"
DAYS_AHEAD = 60          # alleen evenementen die binnen zoveel dagen beginnen
DELAY = 1.0              # seconden tussen verzoeken naar dezelfde site
CACHE_DAYS = 7           # detailpagina na zoveel dagen opnieuw ophalen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "crawler", "data")
