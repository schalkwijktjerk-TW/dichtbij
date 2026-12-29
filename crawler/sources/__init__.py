"""Alle parsers: een functie s_<naam>(bron) per naam die in data/sources.json als "parser" kan staan."""
from . import amstelveen, cinemas, iamsterdam, markets, tours, venues

SOURCES = {name[2:]: parser for module in (iamsterdam, amstelveen, venues, cinemas, markets, tours)
           for name, parser in vars(module).items() if name.startswith("s_")}
