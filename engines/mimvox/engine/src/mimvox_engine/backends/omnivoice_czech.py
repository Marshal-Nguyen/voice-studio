"""Czech units, abbreviations, Roman numerals and the forms of small numbers."""

import re

_UP = "A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ"
_LOW = "a-záčďéěíňóřšťúůýž"
# An abbreviation's full stop that also ends the sentence.
_END = rf"(?P<end>(?=[\"“”»)]*\s*$|[\"“”»)]*\s+[\"„«(]*[{_UP}]))?"

_GEN = "do|od|z|ze|bez|u|během|kolem|okolo|podle|dle|včetně|kromě|vedle|uprostřed|ohledně|místo"
_LOC = "v|ve|na|o|po|při"
_INS = "s|se|před|mezi|nad|pod"


def _list(words):
    return tuple(words.split())


def _units(gender, stems):
    """One "km:kilometr" gives the forms after 1, 2-4, 5 and more, a decimal, and after "za"."""
    ends = {"m": ("", "y", "ů", "u", ""), "f": ("a", "y", "", "y", "u")}[gender]
    out = {}
    for pair in stems.split():
        sign, stem = pair.split(":")
        out[sign] = (gender, *(stem + e for e in ends))
    return out


_UNITS = (
    _units(
        "m",
        "km:kilometr m:metr cm:centimetr mm:milimetr dm:decimetr kg:kilogram g:gram mg:miligram dkg:dekagram l:litr "
        "dl:decilitr ml:mililitr hl:hektolitr ha:hektar ks:kus $:dolar USD:dolar W:watt kW:kilowatt MW:megawatt V:volt "
        "kV:kilovolt Hz:hertz kHz:kilohertz MHz:megahertz GHz:gigahertz kB:kilobajt MB:megabajt GB:gigabajt "
        "TB:terabajt Mb:megabit Mbit:megabit Gbit:gigabit kJ:kilojoul dB:decibel hPa:hektopascal kPa:kilopascal",
    )
    | _units(
        "f",
        "Kč:korun CZK:korun hod:hodin h:hodin min:minut sek:sekund s:sekund t:tun kWh:kilowatthodin MWh:megawatthodin "
        "mAh:miliampérhodin",
    )
    | {
        "%": ("n", "procento", "procenta", "procent", "procenta", "procento"),
        "‰": ("n", "promile", "promile", "promile", "promile", "promile"),
        "€": ("n", "euro", "eura", "eur", "eura", "euro"),
        "£": ("f", "libra", "libry", "liber", "libry", "libru"),
        "°": ("m", "stupeň", "stupně", "stupňů", "stupně", "stupeň"),
        "kcal": ("f", "kilokalorie", "kilokalorie", "kilokalorií", "kilokalorie", "kilokalorii"),
    }
)
_UNITS["EUR"] = _UNITS["€"]


def _with(unit, *tails):
    gender, *forms = _UNITS[unit]
    return (gender, *(f"{form} {tail}" for form, tail in zip(forms, tails * (5 // len(tails)), strict=True)))


_UNITS["°C"] = _with("°", "Celsia")
_UNITS["°F"] = _with("°", "Fahrenheita")
_UNITS["m n. m."] = _with("m", "nad mořem")
_UNITS["l/100 km"] = _with("l", "na sto kilometrů")
for _sign in ("km", "m", "cm", "mm", "dm"):
    for _powers, _word, _long in ("²2", "čtvereční", "čtverečního"), ("³3", "krychlový", "krychlového"):
        _tails = (_word, _word.replace("vý", "vé"), _word.replace("vý", "vých"), _long, _word)
        if _word == "čtvereční":
            _tails = (_word, _word, "čtverečních", _long, _word)
        for _power in _powers:
            _UNITS[_sign + _power] = _with(_sign, *_tails)

_MULTIPLES = {
    "tis": ("m", "tisíc", "tisíce", "tisíc", "tisíce"),
    "mil": ("m", "milion", "miliony", "milionů", "milionu"),
    "mld": ("f", "miliarda", "miliardy", "miliard", "miliardy"),
}


def _any(names):
    return "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))


# "10 s kamarádem" is the preposition and "320 s. a" are pages
_UNIT = rf"(?:(?:{_any(set(_UNITS) - {'s'})})(?![\w²³])|s(?=[,;)/]|\.?\s*$|\.\s+[{_UP}]))"
_RATE = rf"(?:\s?/\s?(?P<per>{_any(u for u in _UNITS if ' ' not in u)})(?![\w²³]))?"

# The whole text of the abbreviation -> words. These may end a sentence, and then the full stop stays.
_LAST = [
    (r"(?:a\s)?(?:atd|t\.\s?d)\.", "a tak dále"),
    (r"(?:a\s)?apod\.", "a podobně"),
    (r"(?:a\s)?atp\.", "a tak podobně"),
    (r"(?:a\s)?aj\.", "a jiné"),
    (r"př\.\s?n\.\s?l\.", "před naším letopočtem"),
    (r"n\.\s?l\.", "našeho letopočtu"),
    (r"spol\.\s?s\s?r\.\s?o\.", "společnost s ručením omezeným"),
    (r"s\.\s?r\.\s?o\.", "es er ó"),
    (r"a\.\s?s\.", "á es"),
    (r"stol\.", "století"),
    (r"Sb\.", "Sbírky"),
    (r"Ph\.\s?D\.", "pé há dé"),
    (r"CSc\.", "cé es cé"),
]
_INSIDE = [
    (r"např\.", "například"),
    (r"t\.\s?j\.|tj\.", "to je"),
    (r"tzn\.", "to znamená"),
    (r"tzv\.", "takzvaně"),
    (r"resp\.", "respektive"),
    (r"popř\.", "popřípadě"),
    (r"příp\.", "případně"),
    (r"zejm\.", "zejména"),
    (r"mj\.", "mimo jiné"),
    (r"vč\.", "včetně"),
    (r"event\.", "eventuálně"),
    (r"pozn\.", "poznámka"),
    (r"nar\.(?=\s*\d|\s+v\b)", "narozen"),
    (rf"(?<=\d\s)s\.(?=\s+[{_LOW}])", "stran"),
    (r"cca\b\.?", "cirka"),
    (r"tel\.(?=\s*:?\s*[+\d])", "telefon"),
    (r"max\.(?=\s*\d)", "maximálně"),
    (r"(?<!\d\s)(?<!\d)min\.(?=\s*\d)", "minimálně"),
    (r"č\.\s?p\.|čp\.", "číslo popisné"),
    (r"č\.\s?j\.|čj\.", "číslo jednací"),
    (r"č\.(?=\s*\d)", "číslo"),
    (r"§(?=\s*\d)", "paragraf"),
    (rf"zn\.(?=\s*[{_UP}])", "značky"),
]
# Abbreviation -> nominative, after a preposition with the genitive, after one with the locative or dative.
_NOUNS = {
    r"hl\.\s?m\.": ("hlavní město", "hlavního města", "hlavním městě"),
    r"str\.": ("strana", "strany", "straně"),
    r"s\.(?=\s*\d)": ("strana", "strany", "straně"),
    rf"ul\.(?=\s*[{_UP}\d])": ("ulice", "ulice", "ulici"),
    r"(?<=\d\.\s)tř\.": ("třída", "třídy", "třídě"),
    r"(?<=\d\.\s)pol\.": ("polovina", "poloviny", "polovině"),
    r"kap\.": ("kapitola", "kapitoly", "kapitole"),
    r"obr\.": ("obrázek", "obrázku", "obrázku"),
    r"tab\.(?=\s*\d)": ("tabulka", "tabulky", "tabulce"),
    r"odst\.": ("odstavec", "odstavce", "odstavci"),
    r"čl\.": ("článek", "článku", "článku"),
    r"okr\.": ("okres", "okresu", "okrese"),
    r"r\.(?=\s*\d{3,4}\b)": ("roku", "roku", "roce"),
    r"l\.(?=\s*\d{4}\b)": ("let", "let", "letech"),
}
# Masculine, feminine.
_TITLES = {
    "prof": ("profesor", "profesorka"),
    "doc": ("docent", "docentka"),
    "ing": ("inženýr", "inženýrka"),
    "mgr": ("magistr", "magistra"),
    "bc": ("bakalář", "bakalářka"),
    "gen": ("generál", "generálka"),
    "p": ("pan", "paní"),
} | dict.fromkeys(("dr", "mudr", "judr", "phdr", "rndr", "paeddr", "mvdr", "thdr", "pharmdr"), ("doktor", "doktorka"))

_SAINTS = _list("""
    Anna Barbora Ludmila Anežka Kateřina Zdislava Markéta Veronika Alžběta Klára Voršila
""")
_QUEENS = ("Alžbět", "Kateřin", "Mari", "Markét", "Viktori", "Johan", "Žofi", "Ann")

_FEM_PLURAL = _list("""
    knihy koruny minuty sekundy hodiny tuny libry ženy dívky holky sestry dcery matky babičky tety kočky krávy ryby
    školy třídy strany stránky kapitoly tabulky věty stěny zdi ceny částky sumy banky karty mapy fotky fotografie
    písmena písně básně hry etapy cesty řeky hory země vesnice obce chaty budovy stavby brány střechy podlahy lampy
    lahve láhve sklenky tašky kabelky krabice krabičky bedny hlavy ruce nohy oči uši rány dávky tablety pilulky kapky
    kávy limonády polévky pizzy housky jahody hrušky švestky okurky cibule brambory vody zprávy opravy úpravy dopravy
    otázky zkoušky chyby změny metody formy normy zásady výhody nevýhody příčiny podmínky smlouvy faktury objednávky
    zásilky nabídky pokuty slevy výstavy přednášky schůzky dohody věže koule skupiny rodiny vrstvy řady série verze
    části položky složky skladby soupravy armády války bitvy rakety lodě dekády noci věci děti nemoci myši lodi
    odpovědi tyče duše garáže krádeže svíčky růže práce šance vteřiny čtvrtiny třetiny poloviny pětiny osoby postavy
    hvězdy planety zastávky linky trasy zatáčky uličky branky trefy výhry prohry porážky remízy sady desky struny noty
    melodie fáze
""")
_FEM_ENDS = _list("""
    iny yny ávy ovny árny írny ovky enky inky ánky ůvky ičky ůžky ížky ihy osti esti ice yně ury ůry éry ýry ily ově
""")
_MASC_SOFT = _list("""
    íce če áře aře íře ýře tele itele ůže nože muže koše peníze pokoje kraje stroje boje čaje oje aje pně konce hrnce
    palce chlapce krajíce věnce vězně uhle kotle pytle
""")
_FEM_SINGULAR = _list("""
    noc věc část odpověď garáž postel láhev zeď krev sůl myš loď obec síť nemoc pomoc tramvaj kancelář mládež tvář
    píseň báseň skříň žákyně daň směs čtvrť pouť labuť krádež řeč tyč klec pec mříž hráz ocel báň
""")
_NEUTER_SOFT = _list("""
    moře pole srdce slunce vejce dítě zvíře kuře štěně kotě hříbě děvče kníže letiště
""")
_NEUTER_LONG = _list("""
    ání ení náměstí století poschodí období nádraží letí výročí pondělí září
""")
_PERSON = _list("""
    psa kocoura koně muže kluka syna bratra studenta člověka kamaráda žáka hráče učitele zaměstnance hosta
""")
_NOT_NOUN = _list("""
    a i nebo či až ze z v ve na do se si je jsou byl byla byly bylo bude ku krát proti plus minus mínus od po při k ke
    s u o za že ale tak jako než před nad pod celá celé celých
""")
_LABELS = (
    r"(?:čísl[oau]|kapitol[ayeu]|stran[aěyu]|část|díl|bod|pokoj|link[aeyu]|tramvaj|verz[ei]|obrázek|tabulka|článek|"
    r"paragraf|odstavec|roku|roce|rok|varianta|skupina|typ|model|úroveň|level)"
)


def _saint(name):
    if name in _SAINTS:
        return "svatá"
    for ends, word in (
        (("ovi",), "svatému"),
        (("em",), "svatým"),
        (("ou", "u"), "svatou"),
        (("y", "ě", "ie"), "svaté"),
        (("a", "e", "ho"), "svatého"),
    ):
        if name.endswith(ends):
            return word
    return "svatý"


def _title(m):
    before, abbr, names = (m.group("prep") or "").strip().lower(), m.group("abbr").lower(), m.group("names").split()
    man, woman = _TITLES[abbr]
    last, after_gen = names[-1], re.fullmatch(_GEN, before) is not None
    soft = man.endswith("ř")
    if last.endswith("á"):
        word = woman
    elif last.endswith("ou"):
        word = woman[:-1] + ("ou" if re.fullmatch(_INS, before) else "u") if woman.endswith("a") else woman
    elif last.endswith("ové"):
        word = woman[:-1] + "y" if woman.endswith("a") else woman
    elif last.endswith("ovi"):
        word = man + ("u" if abbr == "p" else "i" if soft else "ovi")
    elif last.endswith("em"):
        word = man + "em"
    elif last.endswith(("a", "e")) and (after_gen or (len(names) > 1 and names[0].endswith(("a", "e")))):
        word = man + ("e" if soft else "a")
    else:
        word = man
    return f"{m.group('prep') or ''}{word}{m.group('rest')}"


def _numeral(token):
    if not re.fullmatch(r"(?=.)(?:X{0,3})(?:IX|IV|V?I{0,3})", token):
        return None
    values = [{"I": 1, "V": 5, "X": 10}[c] for c in token]
    return sum(-a if a < b else a for a, b in zip(values, [*values[1:], 0], strict=True))


def _ruler(m, ordinal):
    name, n = m.group(1), _numeral(m.group(2))
    # "Pan V." has an initial, "Generace X." a letter
    if n is None or name.startswith("Pan") or (m.group(2) == "X" and m.group("end") is not None):
        return m.group()
    if name.startswith(_QUEENS):
        form = "fem" if name.endswith("y") else "acc_f" if name.endswith("u") else "nom_f"
    elif name.endswith(("ovi", "u")):
        form = "dat"
    elif name.endswith("em"):
        form = "ins"
    else:
        form = "gen" if name.endswith(("a", "e", "ého", "ího")) else "masc"
    word = ordinal(n, form)
    if word is None:
        return m.group()
    return f"{name} {word}" + ("." if m.group("end") is not None else "")


def abbreviations(text, ordinal):
    """``ordinal(n, form)`` is the Czech ordinal in one of the forms of omnivoice_numbers."""
    capital = text[:1].isupper()
    text = re.sub(
        rf"(?<!\w)([{_UP}][{_LOW}]{{2,}})\s+([IVX]+)\.{_END}(?!\s?[{_UP}]\.)",
        lambda m: m.group() if re.fullmatch(f"{_GEN}|{_INS}|po|při", m.group(1).lower()) else _ruler(m, ordinal),
        text,
    )
    text = re.sub(
        rf"(?<![\w.])([IVX]+)\.(?=\s+[{_LOW}])",
        lambda m: f"{n}." if (n := _numeral(m.group(1))) else m.group(),
        text,
    )
    for pattern, words in _LAST:
        text = re.sub(
            rf"(?<![\w.])(?:{pattern}){_END}",
            lambda m, words=words: words + ("." if m.group("end") is not None else ""),
            text,
        )
    for pattern, forms in _NOUNS.items():

        def noun(m, forms=forms):
            prep = (m.group("prep") or "").strip().lower()
            case = 1 if re.fullmatch(_GEN, prep) else 2 if re.fullmatch(f"{_LOC}|k|ke", prep) else 0
            return f"{m.group('prep') or ''}{m.group('day') or ''}{forms[case]}"

        text = re.sub(
            rf"(?<!\w)(?P<prep>(?:{_GEN}|{_LOC}|k|ke)\s+)?(?P<day>\d+\.\s+)?(?<![\w.]){pattern}",
            noun,
            text,
            flags=re.IGNORECASE,
        )
    for pattern, words in _INSIDE:
        text = re.sub(rf"(?<![\w.])(?:{pattern})", words, text, flags=re.IGNORECASE)
    # "Řekl nám." is the pronoun
    text = re.sub(rf"\b(na|od|do|z) nám\.(?=\s*[{_UP}])", r"\1 náměstí", text)
    text = re.sub(rf"\b([{_UP}][{_LOW}]+(?:é|o|ho|ém)) nám\.", r"\1 náměstí", text)
    titles = rf"(?i:{_any(set(_TITLES) - {'p', 'gen'})})|p|gen"
    for _ in range(4):  # "prof. MUDr. Jan Novák": one title at a time
        text = re.sub(
            rf"(?<!\w)(?P<prep>\w+\s+)?(?P<abbr>{titles})\."
            rf"(?P<rest>\s*(?:\w+\.\s*)*(?P<names>[{_UP}][{_LOW}]+(?:\s+[{_UP}][{_LOW}]+)?))",
            _title,
            text,
        )
    text = re.sub(rf"(?<!\w)sv\.\s*([{_UP}][{_LOW}]+)", lambda m: f"{_saint(m.group(1))} {m.group(1)}", text)
    text = re.sub(r"(?<![\d/])(\d+)/(\d+)(?=\s+Sbírky)", r"\1 lomeno \2", text)
    text = re.sub(r"(?<![\d.,:])([01]?\d|2[0-4])\.([0-5]\d)(?=\s*(?:hod(?:in)?\b|h\b))", r"\1:\2", text)
    return text[:1].upper() + text[1:] if capital else text


def _teens(n, words):
    """Genitive, dative, locative and instrumental of 5 to 99."""
    special = {9: "devíti", 10: "deseti"}
    tens, ones = (n, 0) if n < 20 or n % 10 == 0 else (n - n % 10, n % 10)
    out = special.get(tens) or words(tens) + "i"
    return f"{out} {_small(ones, 'm', 'gen', words) if ones > 1 else 'jedna'}" if ones else out


_SMALL = {
    "gen": {2: "dvou", 3: "tří", 4: "čtyř", 100: "sta"},
    "loc": {2: "dvou", 3: "třech", 4: "čtyřech", 100: "stu"},
    "ins": {2: "dvěma", 3: "třemi", 4: "čtyřmi", 100: "stem"},
}
_ONE = {
    "nom": {"m": "jeden", "f": "jedna", "n": "jedno", "u": "jednu", "a": "jednoho"},
    "gen": {"m": "jednoho", "f": "jedné", "n": "jednoho"},
    "loc": {"m": "jednom", "f": "jedné", "n": "jednom"},
    "ins": {"m": "jedním", "f": "jednou", "n": "jedním"},
}


def _small(n, gender, case, words):
    if n == 1:
        return _ONE[case].get(gender, "jedna")
    if case == "nom":
        return "dvě" if n == 2 and gender in ("f", "n", "u") else words(n)
    if n in _SMALL[case]:
        return _SMALL[case][n]
    return _teens(n, words) if 5 <= n < 100 else words(n)


def _gender(n, noun, after):
    """Gender of the noun counted by 1 or 2, guessed from its ending; None when it does not look like a noun."""
    noun, after = noun.lower(), (after or "").lower()
    if not noun or noun in _NOT_NOUN:
        return None
    if n == 1:
        if noun.endswith("u") and len(noun) > 2:
            return "u"
        if noun in _PERSON or noun.endswith(("ého", "ího")):
            return "a"
        if noun.endswith(("ista", "předseda", "kolega", "hrdina", "správce", "soudce", "zástupce", "průvodce")):
            return "m"
        if noun.endswith(("o", "é", "iště", *_NEUTER_LONG)) or noun in _NEUTER_SOFT:
            return "n"
        if noun.endswith(("a", "á", "e", "ě", "ost")) or noun in _FEM_SINGULAR:
            return "f"
        return "m"
    if noun.endswith(("é", "á")) or (noun.endswith("í") and not noun.endswith(_NEUTER_LONG)):
        return _gender(2, after, "") if after and not after.endswith(("é", "á", "í")) else None
    if noun.endswith(("a", "í", *_FEM_ENDS)) or noun in _FEM_PLURAL:
        return "m" if noun.endswith(("íčky", "áčky", "síce", "níny")) and noun not in _FEM_PLURAL else "f"
    return "f" if noun.endswith(("e", "ě")) and not noun.endswith(_MASC_SOFT) else "m"


def _case(prep):
    prep = (prep or "").strip().lower()
    return next((c for c, names in (("gen", _GEN), ("loc", _LOC), ("ins", _INS)) if re.fullmatch(names, prep)), "nom")


_CENTS = {
    "Kč": ("m", "haléř", "haléře", "haléřů", "haléře"),
    "€": ("m", "cent", "centy", "centů", "centu"),
    "$": ("m", "cent", "centy", "centů", "centu"),
}
_CENTS |= {"CZK": _CENTS["Kč"], "EUR": _CENTS["€"], "USD": _CENTS["$"]}


def _amount(n, unit, case, words):
    gender, one, few, many, part = unit[:5]
    noun = (part if n == 1 else many) if case == "gen" else one if n == 1 else few if 2 <= n <= 4 else many
    return f"{_small(n, gender, case, words)} {noun}"


def numbers(text, words, decimal):
    """Numbers with a unit, and 1 to 100 where the form depends on the preposition or the noun."""

    def amount(whole, frac, gender, case):
        return decimal(whole, frac) if frac else _small(int(whole), gender, case, words)

    def measured(m):
        low, low_frac, whole, frac = m.group("low", "low_frac", "whole", "frac")
        multiple, unit, per = m.group("multiple", "unit", "per")
        if len(whole) > 15 or not (multiple or unit):
            return m.group()
        case = "gen" if _case(m.group("prep")) == "gen" else "nom"
        if frac and len(frac) == 2 and unit in _CENTS and not multiple and not low:
            coins = "" if frac == "00" else f" {_amount(int(frac), _CENTS[unit], case, words)}"
            price = f"{m.group('prep') or ''}{_amount(int(whole), _UNITS[unit], case, words)}{coins}"
            return price + (f" za {_UNITS[per][5]}" if per else "")
        counted_unit = _MULTIPLES[multiple] if multiple else _UNITS[unit]
        out = m.group("prep") or ""
        if low:
            out += f"{amount(low, low_frac, counted_unit[0], case)} {m.group('to')} "
        if frac:
            out += f"{decimal(whole, frac)} {counted_unit[4]}"
        else:
            out += _amount(int(whole), counted_unit, case, words)
        if multiple and unit:
            out += " " + _UNITS[unit][3]
        if per:
            out += " za " + _UNITS[per][5]
        return out + ("." if m.group().endswith(".") and m.group("end") is not None else "")

    def counted(m):
        prep, low, n, noun, after = m.group("prep", "low", "n", "noun", "after")
        if int(n) > 100 or (low and int(low) > 100):
            return m.group()
        if re.search(rf"(?i)\b{_LABELS}\s+$", m.string[max(m.start() - 20, 0) : m.start()]):
            return m.group()
        name, case = (noun or "").lower(), _case(prep)
        if (case == "loc" and not name.endswith("ch")) or (case == "ins" and not name.endswith(("i", "y", "ma"))):
            case = "nom"
        gender = _gender(min(int(n), 2), name, after)
        if case == "nom" and (gender is None or (int(n) > 2 and not (low and int(low) <= 2))):
            return m.group()
        if case == "gen":
            gender = "f" if name.endswith(("y", "e", "é", "i")) else "m"
        elif int(n) > 4:
            gender = "m" if name.endswith("ů") or name in ("let", "dní") else "f"
        out = prep or ""
        if low:
            out += f"{_small(int(low), gender, case, words)} {m.group('to')} "
        return f"{out}{_small(int(n), gender, case, words)}"

    mark = rf"(?:{_any(_MULTIPLES)})\b|{_UNIT}"
    text = re.sub(r"(?<![\w-])[-−](?=\d+(?:,\d+)?\s*°)", "mínus ", text)
    text = re.sub(r"(?<![\w+])\+(?=\d+(?:,\d+)?\s*°)|(?<=\d)\s?\+\s?(?=\d)", " plus ", text)
    text = re.sub(rf"(?<![\w.,:/-])(\d+(?:,\d+)?)-(?=\d+(?:,\d+)?\s*(?:{mark}))", r"\1 až ", text)
    text = re.sub(r"([€$£])\s?(\d+(?:[.,]\d+)?)(?!\d)", r"\2 \1", text)
    text = re.sub(r"(?<![\w.,])(\d+)\s?[x×]\s?(?=\d)", r"\1 krát ", text)
    text = re.sub(
        r"(?<![\w.,])(\d{1,3})(?:\s?[x×]|-?krát)(?!\w)",
        lambda m: {"1": "jednou", "2": "dvakrát"}.get(m.group(1)) or words(int(m.group(1))) + "krát",
        text,
    )
    prep = rf"(?P<prep>\b(?:{_GEN}|{_LOC}|{_INS})\s+)?"
    text = re.sub(
        rf"(?i:{prep})(?:(?<![\w.,:/-])(?P<low>\d+)(?:,(?P<low_frac>\d+))?\s+(?P<to>až|nebo)\s+)?"
        r"(?<![\w.,:/-])(?P<whole>\d+)(?:[.,](?P<frac>\d+))?(?![.,]?\d)\s*"
        rf"(?:(?P<multiple>{_any(_MULTIPLES)})\b\.?\s*)?(?:(?P<unit>{_UNIT}){_RATE}"
        rf"(?:(?<=hod|min|sek)\.)?)?{_END}",
        measured,
        text,
    )
    text = re.sub(r"\bv Kč(?!\w)", "v korunách", text)
    loose = _any(("Kč", "CZK", "%", "€", "km", "kg", "cm", "mm"))
    text = re.sub(
        rf"(?<!\w)({loose}){_RATE}(?![\w²³])",
        lambda m: f" {_UNITS[m.group(1)][3]}" + (f" za {_UNITS[m.group('per')][5]}" if m.group("per") else ""),
        text,
    )
    text = re.sub(r" {2,}", " ", text)
    return re.sub(
        rf"(?i:{prep})(?:(?<![\w.,:/-])(?P<low>\d{{1,3}})\s+(?P<to>až|nebo|a)\s+)?"
        rf"(?<![\w.,:/-])(?P<n>\d{{1,3}})(?![\w:/-]|[.,]\d)"
        rf"(?=(?:\s+(?P<noun>[{_LOW}]+)(?:\s+(?P<after>[{_LOW}]+))?)?)",
        counted,
        text,
    )
