"""Zoekpatronen in titels en beschrijvingen, gebruikt voor categorie en populariteit."""

R_CURSUS = r"workshop|cursus|training|work-?out|\byoga|(?<!en )\bles\b(?= in| voor|$)|\blessen\b|zwemles|yogales|atelier|quiz|bingo|kamp\b|vakantiekamp|zelf maken|pottenbakken|knutsel|" \
           r"robotica|maakplaats|boekstart|sauna|ceremonie|game developers|knipt|jumpen|discozwemmen|speurtocht|spelen\b"
R_LEZING = r"lezing|debat|\btalk:|\btalkshow|in gesprek|publieke tribune|college\b|boekenborrel|literair cafe|poeziecafe|science & cocktails|" \
           r"plein publiek|operatie interview|nationaal gesprek|filosofie|awards|presenteert: de avond"
R_TOUR = r"rondleiding|wandel|\btours?\b(?! 20)|excursie|\broute\b|kunstroute|\bcruise|rondvaart|stadsspel|fietstocht|vaartocht|expeditie"
R_FILM = r"\bfilm(s|vertoning|special|avond|middag)?\b|cine(manita|dialoog)|\bmovies?\b|b-movie|documentaire|\bidfa\b|film score|iffr"
R_EXPO = r"\bexpo\b|expositie|tentoonstelling|exhibition|\bart show"
R_MARKT = r"(?<!land)markt\b|\bmarket\b|braderie|\bbeurs\b|beurzen|huishoudbeurs|art fair|platenbeurs"
R_FESTIVAL = r"festival|winterparadijs|korendagen|weekender"
R_UITGAAN = r"clubnacht|studentendisco|\bdisco\b|(?<!ada )\brave\b|\bnye\b|new years? eve|oud (&|en) nieuw|we love \d|\bclub night|afterparty|dance again|" \
            r"rooftop party|dine & dj|40up|\bfeest\b|birthday bash|year party"
R_MUZIEK = r"concert|\bband\b|\bjazz\b|orkest|orchestra|\bkoor\b|album|\bep\b|release|\btribute\b|\(live\)|ensemble|kwartet|quartet|muziek\b|\bdj\b"
R_THEATER = r"theater|cabaret|comedy|musical|voorstelling|impro\b|toneel|\bopera\b|ballet|circus|poppen"
R_BIOSCOOP = r"\bcinema\b|lab111|filmhallen|eye filmmuseum|tuschinski|kriterion|the movies"
