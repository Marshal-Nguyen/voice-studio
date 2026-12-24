"""Numbers, dates and times in the languages num2words speaks, except Ukrainian and English, which have rules of their
own in ``omnivoice_text.py``. That file loads this one by path, so it imports only the standard library."""

import re

_LOWER = "[" + "".join(filter(str.islower, map(chr, [*range(0x61, 0x590), *range(0x1E00, 0x2000)]))) + "]"

# An abbreviation's full stop that also ends the sentence.
_ENDS = r"(?P<end>(?=\s*$|\s+[A-ZÀ-ÞĀ-ſА-ЯЁІЎ]))?"

_DOT_GROUPS = frozenset(
    ["ca", "da", "de", "el", "es", "id", "is", "it", "nl", "no", "pt", "ro", "sl", "sr", "tr", "uk", "vi"]
)
_COMMA_GROUPS = frozenset(["ar", "bn", "cy", "fa", "he", "ja", "kn", "ko", "te", "th"])

_MONTHS = {
    "ar": "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر",
    "be": "студзеня лютага сакавіка красавіка мая чэрвеня ліпеня жніўня верасня кастрычніка лістапада снежня",
    "bn": "জানুয়ারী ফেব্রুয়ারী মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর",
    "ca": "gener febrer març abril maig juny juliol agost setembre octubre novembre desembre",
    "cs": "ledna února března dubna května června července srpna září října listopadu prosince",
    "cy": "Ionawr Chwefror Mawrth Ebrill Mai Mehefin Gorffennaf Awst Medi Hydref Tachwedd Rhagfyr",
    "da": "januar februar marts april maj juni juli august september oktober november december",
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
    "fa": "ژانویهٔ فوریهٔ مارس آوریل مهٔ ژوئن ژوئیهٔ اوت سپتامبر اکتبر نوامبر دسامبر",
    "fi": "tammikuuta helmikuuta maaliskuuta huhtikuuta toukokuuta kesäkuuta heinäkuuta elokuuta syyskuuta lokakuuta "
    "marraskuuta joulukuuta",
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
    "he": "ינואר פברואר מרץ אפריל מאי יוני יולי אוגוסט ספטמבר אוקטובר נובמבר דצמבר",
    "hu": "január február március április május június július augusztus szeptember október november december",
    "id": "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember",
    "is": "janúar febrúar mars apríl maí júní júlí ágúst september október nóvember desember",
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre",
    "kk": "қаңтар ақпан наурыз сәуір мамыр маусым шілде тамыз қыркүйек қазан қараша желтоқсан",
    "kn": "ಜನವರಿ ಫೆಬ್ರವರಿ ಮಾರ್ಚ್ ಏಪ್ರಿಲ್ ಮೇ ಜೂನ್ ಜುಲೈ ಆಗಸ್ಟ್ ಸೆಪ್ಟೆಂಬರ್ ಅಕ್ಟೋಬರ್ ನವೆಂಬರ್ ಡಿಸೆಂಬರ್",
    "lt": "sausio vasario kovo balandžio gegužės birželio liepos rugpjūčio rugsėjo spalio lapkričio gruodžio",
    "lv": "janvāris februāris marts aprīlis maijs jūnijs jūlijs augusts septembris oktobris novembris decembris",
    "nl": "januari februari maart april mei juni juli augustus september oktober november december",
    "no": "januar februar mars april mai juni juli august september oktober november desember",
    "pl": "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia",
    "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro",
    "ro": "ianuarie februarie martie aprilie mai iunie iulie august septembrie octombrie noiembrie decembrie",
    "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря",
    "sk": "januára februára marca apríla mája júna júla augusta septembra októbra novembra decembra",
    "sl": "januarja februarja marca aprila maja junija julija avgusta septembra oktobra novembra decembra",
    "sr": "januara februara marta aprila maja juna jula avgusta septembra oktobra novembra decembra",
    "sv": "januari februari mars april maj juni juli augusti september oktober november december",
    "te": "జనవరి ఫిబ్రవరి మార్చి ఏప్రిల్ మే జూన్ జులై ఆగస్టు సెప్టెంబర్ అక్టోబర్ నవంబర్ డిసెంబర్",
    "th": "มกราคม กุมภาพันธ์ มีนาคม เมษายน พฤษภาคม มิถุนายน กรกฎาคม สิงหาคม กันยายน ตุลาคม พฤศจิกายน ธันวาคม",
    "uk": "січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня",
    "tr": "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık",
}
_MONTHS = {lang: names.split() for lang, names in _MONTHS.items()}
_MONTHS_ALSO = {
    "lv": [
        "janvārī",
        "februārī",
        "martā",
        "aprīlī",
        "maijā",
        "jūnijā",
        "jūlijā",
        "augustā",
        "septembrī",
        "oktobrī",
        "novembrī",
        "decembrī",
    ],
    "sl": [
        "januar",
        "februar",
        "marec",
        "april",
        "maj",
        "junij",
        "julij",
        "avgust",
        "september",
        "oktober",
        "november",
        "december",
    ],
    "sr": [
        "januar",
        "februar",
        "mart",
        "april",
        "maj",
        "jun",
        "jul",
        "avgust",
        "septembar",
        "oktobar",
        "novembar",
        "decembar",
    ],
}
_DATE = {
    "ca": "{d} de {m} de {y}",
    "es": "{d} de {m} de {y}",
    "he": "{d} ב{m} {y}",
    "hu": "{y}. {m} {d}.",
    "ja": "{y}年{n}月{d}日",
    "kk": "{y} жылғы {d} {m}",
    "ko": "{y}년 {n}월 {d}일",
    "lt": "{y} m. {m} {d} d.",
    "pt": "{d} de {m} de {y}",
    "uk": "{d} {m} {y} року",
    "vi": "{d} tháng {n} năm {y}",
}
_DOT_DATES = frozenset(["cs", "da", "de", "fi", "is", "lv", "no", "sk", "sl", "sr"])

# 1-19, then the tens from 20 to 100: the nominative masculine ordinals num2words does not have.
_ORDINALS = {
    "cs": "první druhý třetí čtvrtý pátý šestý sedmý osmý devátý desátý jedenáctý dvanáctý třináctý čtrnáctý patnáctý "
    "šestnáctý sedmnáctý osmnáctý devatenáctý dvacátý třicátý čtyřicátý padesátý šedesátý sedmdesátý osmdesátý "
    "devadesátý stý",
    "sk": "prvý druhý tretí štvrtý piaty šiesty siedmy ôsmy deviaty desiaty jedenásty dvanásty trinásty štrnásty "
    "pätnásty šestnásty sedemnásty osemnásty devätnásty dvadsiaty tridsiaty štyridsiaty päťdesiaty šesťdesiaty "
    "sedemdesiaty osemdesiaty deväťdesiaty stý",
    "sr": "prvi drugi treći četvrti peti šesti sedmi osmi deveti deseti jedanaesti dvanaesti trinaesti četrnaesti "
    "petnaesti šesnaesti sedamnaesti osamnaesti devetnaesti dvadeseti trideseti četrdeseti pedeseti šezdeseti "
    "sedamdeseti osamdeseti devedeseti stoti",
    "lv": "pirmais otrais trešais ceturtais piektais sestais septītais astotais devītais desmitais vienpadsmitais "
    "divpadsmitais trīspadsmitais četrpadsmitais piecpadsmitais sešpadsmitais septiņpadsmitais astoņpadsmitais "
    "deviņpadsmitais divdesmitais trīsdesmitais četrdesmitais piecdesmitais sešdesmitais septiņdesmitais "
    "astoņdesmitais deviņdesmitais simtais",
    "lt": "pirmas antras trečias ketvirtas penktas šeštas septintas aštuntas devintas dešimtas vienuoliktas dvyliktas "
    "tryliktas keturioliktas penkioliktas šešioliktas septynioliktas aštuonioliktas devynioliktas dvidešimtas "
    "trisdešimtas keturiasdešimtas penkiasdešimtas šešiasdešimtas septyniasdešimtas aštuoniasdešimtas "
    "devyniasdešimtas šimtas",
    "is": "fyrsti annar þriðji fjórði fimmti sjötti sjöundi áttundi níundi tíundi ellefti tólfti þrettándi fjórtándi "
    "fimmtándi sextándi sautjándi átjándi nítjándi tuttugasti þrítugasti fertugasti fimmtugasti sextugasti "
    "sjötugasti átttugasti nítugasti hundraðasti",
}
_ORDINALS = {lang: names.split() for lang, names in _ORDINALS.items()}
# In Czech and Slovak both parts of 21st are ordinals, in the others only the last one.
_TENS_ORDINAL = frozenset(("cs", "sk", "is"))

# Nominative masculine ending -> the other forms, in the order of _FORMS; the first ending that fits counts.
_FORMS = ("masc", "nom_f", "neut", "gen", "dat", "loc", "ins", "acc_f", "fem", "plural")
_ENDINGS = {
    "cs": ("ý á é ého ému ém ým ou é ých", "í í í ího ímu ím ím í í ích"),
    "sk": (
        "tretí tretia tretie tretieho tretiemu treťom tretím tretiu tretej tretích",
        "ý á é ého ému om ým ú ej ých",
        "y a e eho emu om ym u ej ych",
    ),
    "pl": (
        "gi ga gie giego giemu gim gim gą giej gich",
        "ci cia cie ciego ciemu cim cim cią ciej cich",
        "y a e ego emu ym ym ą ej ych",
    ),
}
_ENDINGS = {
    lang: {form: [(row[0], row[i]) for row in rows] for i, form in enumerate(_FORMS)}
    for lang, rows in ((lang, [row.split() for row in rows]) for lang, rows in _ENDINGS.items())
} | {
    "be": {
        "gen": (("другі", "другога"), ("трэці", "трэцяга"), ("ы", "ага")),
        "loc": (("другі", "другім"), ("трэці", "трэцім"), ("ы", "ым")),
    },
    "sl": {"gen": (("i", "ega"),)},
    "sr": {"gen": (("treći", "trećeg"), ("i", "og")), "fem": (("i", "e"),)},
    "lv": {"gen": (("ais", "ā"),), "loc": (("ais", "ajā"),)},
    "lt": {"acc_f": (("čias", "čią"), ("as", "ą"))},
}


def _inflect(words, lang, form, count=1):
    """The last ``count`` words of an ordinal in another form."""
    out = words.split(" ")
    for i in range(max(0, len(out) - count), len(out)):
        for end, new in _ENDINGS[lang][form]:
            if out[i].endswith(end):
                out[i] = out[i][: -len(end)] + new
                break
    return " ".join(out)


def _ordinal(n, lang, words, form=""):
    """None when the ordinal is not known."""
    names = _ORDINALS.get(lang)
    if names is None:
        out = words(n, to="ordinal")
        if lang == "da":
            out = out.replace("tredivete", "tredivte")
        if not out or out == str(n):
            return None
    elif n == 100:
        out = names[-1]
    else:
        rest = n % 100
        head, n = (words(n - rest) + " " if n >= 100 else ""), rest
        if not n:
            return None
        if n < 20:
            out = head + names[n - 1]
        elif n % 10 == 0:
            out = head + names[17 + n // 10]
        else:
            tens = names[17 + n // 10] if lang in _TENS_ORDINAL else words(n // 10 * 10)
            out = f"{head}{tens} {'og ' if lang == 'is' else ''}{names[n % 10 - 1]}"
    if form:
        both = lang in ("cs", "sk", "pl") and n % 100 > 20 and n % 10
        out = _inflect(out, lang, form, 2 if both else 1)
    return out


def _grouped(text, lang):
    """1.250.000 and 1,250,000 -> 1250000."""
    if lang in _DOT_GROUPS:
        text = re.sub(r"(?<![\d.,])\d{1,3}(?:\.\d{3})+(?![\d.]\d|\d)", lambda m: m.group().replace(".", ""), text)
    if lang in _COMMA_GROUPS:
        text = re.sub(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?![\d,]\d|\d)", lambda m: m.group().replace(",", ""), text)
    return re.sub(
        r"(?<![\d.,])\d{1,3}(?:(?:\.\d{3}){2,}|(?:,\d{3}){2,})(?![\d.,]\d|\d)",
        lambda m: re.sub(r"\D", "", m.group()),
        text,
    )


def _numeric_dates(text, lang):
    """28.10.2026, 28/10/2026 and 2026-10-28 -> the date with the month's name."""
    months = _MONTHS.get(lang)
    pattern = _DATE.get(lang, "{d}. {m} {y}" if lang in _DOT_DATES else "{d} {m} {y}")
    if months is None and "{m}" in pattern:
        return text

    def named(whole, day, month, year):
        day, month = int(day), int(month)
        if not (1 <= day <= 31 and 1 <= month <= 12):
            return whole
        name = months[month - 1] if months else ""
        out = pattern.format(d=day, n=month, m=name, y=year)
        return out.replace(f"de {name}", f"d'{name}") if lang == "ca" and name[0] in "ao" else out

    text = re.sub(
        r"(?<![\d.,/-])(\d{4})(-|/|\. ?)(\d{1,2})\2(\d{1,2})(?![\d/-]|\.\d)(\.(?=\s+" + _LOWER + r"))?",
        lambda m: named(m.group(), m.group(4), m.group(3), m.group(1)),
        text,
    )
    return re.sub(
        r"(?<![\d.,/-])(\d{1,2})(\. ?|/|-)(\d{1,2})\2(\d{4})(?![\d/-]|\.\d)",
        lambda m: named(m.group(), m.group(1), m.group(3), m.group(4)),
        text,
    )


_DE_DATIVE = r"am|im|zum|zur|vom|beim|bis|ab|seit|dem|den|des|der|einem|einer|eines|diesem|diesen|jedem|jeden"


def _german(text, words):
    def ordinal(m):
        before, n = m.group(1), int(m.group(2))
        out = words(n, to="ordinal")
        low = before.strip().lower()
        if low in ("der", "die", "das"):
            return f"{before}{out}"
        return f"{before}{out}n"

    months = "|".join(_MONTHS["de"])
    after = r"\.(?=\s*(?:und|oder|bis|[-–/])?\s*[^\W\d_]|\s*(?:und|oder|bis|[-–/])\s*\d)"
    text = re.sub(rf"(?i)\b((?:{_DE_DATIVE}|die|das)\s+)(\d{{1,3}}){after}", ordinal, text)
    text = re.sub(
        rf"\b(\d{{1,2}})\.\s*[-–]\s*(\d{{1,2}})\.(?=\s*(?:{months})\b)",
        lambda m: " bis ".join(words(int(n), to="ordinal") + "r" for n in m.groups()),
        text,
    )
    text = re.sub(
        rf"((?:ten|\d\.)\s*(?:und|oder|bis|[-–/])\s*)(\d{{1,2}})\.(?=\s*(?:{months}|Jahrhundert))",
        lambda m: f"{m.group(1)}{words(int(m.group(2)), to='ordinal')}n",
        text,
    )
    text = re.sub(rf"\b(\d{{1,2}})\.(?=\s*(?:{months})\b)", lambda m: words(int(m.group(1)), to="ordinal") + "r", text)
    return re.sub(rf"\b(\d{{1,3}})\.(?=\s+{_LOWER})", lambda m: words(int(m.group(1)), to="ordinal"), text)


def _hungarian(text, words):
    months = "|".join(_MONTHS["hu"])

    def day(n, end):
        n = int(n)
        out = "else" if n == 1 else words(n, to="ordinal")
        if end:
            return out + end
        return "elseje" if n == 1 else out + ("a" if out.endswith(("adik", "odik")) else "e")

    def dated(m):
        start = f"{day(m.group(2), '')}{m.group(3)}" if m.group(2) else ""
        return f"{m.group(1)}{start}{day(m.group(4), m.group(5))}"

    text = re.sub(rf"\b(\d{{4}})\.(?=\s+(?:{months})\b)", r"\1", text, flags=re.IGNORECASE)
    return re.sub(
        rf"\b((?:{months})\s+)(?:(\d{{1,2}})\.?(\s*[–-]\s*))?(\d{{1,2}})(?:-(\w+)|\.|(?![\w.]))",
        dated,
        text,
        flags=re.IGNORECASE,
    )


def _russian(text, words):
    def ordinal(n, case="n", gender="m"):
        return words(n, to="ordinal", case=case, gender=gender)

    months = "|".join(_MONTHS["ru"])
    text = re.sub(
        rf"\b([Вв]о?\s+)(\d{{3,4}})\s+г\.{_ENDS}",
        lambda m: f"{m.group(1)}{ordinal(int(m.group(2)), 'p')} году{'' if m.group('end') is None else '.'}",
        text,
    )
    text = re.sub(
        rf"\b(\d{{3,4}})\s+г\.{_ENDS}",
        lambda m: f"{ordinal(int(m.group(1)), 'g')} года{'' if m.group('end') is None else '.'}",
        text,
    )
    text = re.sub(
        rf"\b(от|с)\s+(\d{{1,2}})\s+(до|по)\s+(\d{{1,2}})(?=\s+(?:{months})\b)",
        lambda m: (
            f"с {ordinal(int(m.group(2)), 'g', 'n')} по {ordinal(int(m.group(4)), 'n', 'n')}"
            if m.group(1) == "от" or m.group(3) == "по"
            else m.group()
        ),
        text,
    )
    text = re.sub(
        rf"\b(\d{{1,2}})(?:-?го)?(\s+(?:{months}))(\s+\d{{3,4}}\b(?!\s+год))?",
        lambda m: (
            ordinal(int(m.group(1)), "g", "n")
            + m.group(2)
            + (f" {ordinal(int(m.group(3)), 'g')}" if m.group(3) else "")
        ),
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\b(\d{3,4})\s+году\b", lambda m: f"{ordinal(int(m.group(1)), 'p')} году", text)
    text = re.sub(r"\b(\d{3,4})\s+года\b", lambda m: f"{ordinal(int(m.group(1)), 'g')} года", text)
    text = re.sub(r"\b(\d{4})\s+год\b", lambda m: f"{ordinal(int(m.group(1)))} год", text)
    ends = {
        "й": "n m", "ый": "n m", "ий": "n m", "я": "n f", "ая": "n f", "е": "n n", "ое": "n n", "го": "g m",
        "ого": "g m", "му": "d m", "ому": "d m", "м": "p m", "ом": "p m", "ю": "a f", "ую": "a f", "ой": "g f",
    }  # fmt: skip
    return re.sub(
        r"\b(\d+)-(" + "|".join(sorted(ends, key=len, reverse=True)) + r")\b",
        lambda m: ordinal(int(m.group(1)), *ends[m.group(2)].split()),
        text,
    )


# The year as an ordinal that agrees with the word for "year": before it, after it, the word in full, the form.
_YEARS = {
    "pl": (
        (r"\b[Ww]e?\s+", r"(?:roku\b|r\.)", "roku", "loc"),
        (r"\b", r"(?:roku\b|r\.)", "roku", "gen"),
        (r"\b", r"rok\b", "rok", ""),
    ),
    "be": (
        (r"\b", r"годзе\b", "годзе", "loc"),
        (r"\b[Уу]\s+", r"г\.", "годзе", "loc"),
        (r"\b", r"(?:года\b|г\.)", "года", "gen"),
        (r"\b", r"год\b", "год", ""),
    ),
    "lv": ((r"\b", r"gada\b", "gada", "gen"), (r"\b", r"gadā\b", "gadā", "loc")),
    "sr": ((r"\b", r"godine\b", "godine", "fem"),),
}


def _years(text, lang, words):
    for before, after, year, form in _YEARS[lang]:

        def said(m, year=year, form=form):
            n = _ordinal(int(m.group(2)), lang, words, form)
            stop = "." if m.group().endswith(".") and m.group("end") is not None else ""
            return m.group() if n is None else f"{m.group(1)}{n} {year}{stop}"

        text = re.sub(rf"({before})(\d{{3,4}})\.?\s+{after}{_ENDS}", said, text)
    return text


def _dates(text, lang, words):
    if lang == "de":
        return _german(text, words)
    if lang == "hu":
        return _hungarian(text, words)
    if lang == "ru":
        return _russian(text, words)
    months = _MONTHS.get(lang)
    if months is None:
        return text
    names = "|".join(sorted(months + _MONTHS_ALSO.get(lang, []), key=len, reverse=True))
    if lang == "lt":
        return re.sub(
            rf"\b((?:{names})\s+)(\d{{1,2}})(?:\s*d\.|(?=\s+dien))",
            lambda m: (
                m.group(1)
                + (_ordinal(int(m.group(2)), lang, words, "acc_f") or m.group(2))
                + (" dieną" if m.group(0).endswith(".") else "")
            ),
            text,
            flags=re.IGNORECASE,
        )
    form = {"cs": "gen", "sk": "gen", "pl": "gen", "be": "gen", "sl": "gen", "sr": "gen"}.get(lang)
    if form or lang in ("da", "fi", "is", "lv", "no", "sv"):

        def day(m):
            first, to, n, month = m.groups()
            use = form or ("loc" if lang == "lv" and month.endswith(("ī", "ā")) else "")
            start = f"{_ordinal(int(first), lang, words, use) or first}{to}" if first else ""
            return f"{start}{_ordinal(int(n), lang, words, use) or n} {month}"

        text = re.sub(
            rf"\b(?:(\d{{1,2}})\.?(\s*(?:[–-]|až|do|da|да|til|till)\s*))?(\d{{1,2}})\.?\s*({names})\b",
            day,
            text,
            flags=re.IGNORECASE,
        )
        if lang in ("pl", "be"):
            text = re.sub(
                rf"\b({names})\s+(\d{{4}})\b",
                lambda m: f"{m.group(1)} {_ordinal(int(m.group(2)), lang, words, 'gen') or m.group(2)}",
                text,
                flags=re.IGNORECASE,
            )
    first = {"fr": "premier", "it": "primo", "pt": "primeiro", "ro": "întâi"}.get(lang)
    if first:
        de = "de " if lang == "pt" else ""
        text = re.sub(rf"(?<![\w.,-])1(?=\s+{de}(?:{names})\b)", first, text, flags=re.IGNORECASE)
    if lang in _YEARS:
        text = _years(text, lang, words)
    return text


def _marked_ordinals(text, lang, words):
    """Ordinals with a mark: 2e, 3º, 5:e and, where a full stop makes an ordinal, "20." before a word."""

    def said(n, fem=False):
        out = _ordinal(int(n), lang, words) or n
        return re.sub(r"o\b", "a", out) if fem else out

    if lang == "fr":
        text = re.sub(r"\b1(er|re|ère)\b", lambda m: "premier" if m.group(1) == "er" else "première", text)
        return re.sub(r"\b(\d+)(?:e|è|ème|eme|nde?)\b", lambda m: said(m.group(1)), text)
    if lang in ("es", "it", "pt"):
        return re.sub(r"\b(\d+)\.?([ºª])", lambda m: said(m.group(1), m.group(2) == "ª"), text)
    if lang == "nl":
        return re.sub(r"\b(\d+)(?:ste|de|e)\b", lambda m: said(m.group(1)), text)
    if lang == "sv":
        return re.sub(r"\b(\d+):[ea]\b", lambda m: said(m.group(1)), text)
    if lang in _AGREE:
        return _before_noun(text, lang, words)
    if lang in ("da", "fi", "hu", "is", "lv", "no", "sl", "sr", "tr"):
        return re.sub(rf"\b(\d{{1,3}})\.(?=\s+{_LOWER})", lambda m: said(m.group(1)), text)
    return text


_GENITIVE = {
    "be": "адзін аднаго два двух тры трох чатыры чатырох пяць пяці шэсць шасці сем сямі восем васьмі дзевяць дзевяці "
    "дзесяць дзесяці адзінаццаць адзінаццаці дванаццаць дванаццаці трынаццаць трынаццаці чатырнаццаць чатырнаццаці "
    "пятнаццаць пятнаццаці шаснаццаць шаснаццаці семнаццаць семнаццаці сямнаццаць сямнаццаці васямнаццаць васямнаццаці "
    "дзевятнаццаць дзевятнаццаці дваццаць дваццаці трыццаць трыццаці сорак сарака пяцьдзясят пяцідзесяці "
    "шэсцьдзясят шасцідзесяці семдзесят сямідзесяці восемдзесят васьмідзесяці сто ста",
    "pl": "jeden jednego dwa dwóch trzy trzech cztery czterech pięć pięciu sześć sześciu siedem siedmiu osiem ośmiu "
    "dziewięć dziewięciu dziesięć dziesięciu jedenaście jedenastu dwanaście dwunastu trzynaście trzynastu czternaście "
    "czternastu piętnaście piętnastu szesnaście szesnastu siedemnaście siedemnastu osiemnaście osiemnastu "
    "dziewiętnaście dziewiętnastu dwadzieścia dwudziestu trzydzieści trzydziestu czterdzieści czterdziestu "
    "pięćdziesiąt pięćdziesięciu sześćdziesiąt sześćdziesięciu siedemdziesiąt siedemdziesięciu osiemdziesiąt "
    "osiemdziesięciu dziewięćdziesiąt dziewięćdziesięciu sto stu dwieście dwustu trzysta trzystu czterysta czterystu "
    "pięćset pięciuset sześćset sześciuset siedemset siedmiuset osiemset ośmiuset dziewięćset dziewięciuset",
}
_GENITIVE = {
    lang: dict(zip(w[::2], w[1::2], strict=True)) for lang, w in ((k, v.split()) for k, v in _GENITIVE.items())
}
_AFTER = {"be": "ад|да|каля", "pl": "od|do|około|powyżej|poniżej", "ru": "от|до|около|более|менее|свыше"}


def _genitives(text, lang, words):
    """A number below 1000 after a preposition that takes the genitive; a larger one is often a year."""

    def said(m):
        n = int(m.group(2))
        if lang == "ru":
            return m.group(1) + words(n, case="genitive")
        out = words(n).split(" ")
        # Polish keeps the last "jeden" of 21 as it is
        last = [out.pop()] if lang == "pl" and len(out) > 1 and out[-1] == "jeden" else []
        return m.group(1) + " ".join([_GENITIVE[lang].get(w, w) for w in out] + last)

    return re.sub(rf"(?i)\b((?:{_AFTER[lang]})\s+)(\d{{1,3}})(?![\d]|[.,:]\d)", said, text)


_AGREE = {
    "cs": {
        "gen": "z ze do od bez u podle během kolem okolo vedle kromě konce konci koncem začátku začátkem polovině "
        "průběhu",
        "loc": "v ve na o po při",
        "dat": "k ke proti",
        # masculine and neuter nouns that look feminine in the locative
        "nouns": "místě městě patře kole čísle roce díle domě bodě okrese obvodě dni měsíci",
        "adjectives": "ého gen ému dat ém loc ým ins ou acc_f ých plural ý masc á nom_f é fem",
    },
    "sk": {
        "gen": "z zo do od bez u podľa počas okolo vedľa konca konci koncom začiatku začiatkom polovici",
        "loc": "v vo na o po pri",
        "dat": "k ku proti",
        "nouns": "mieste meste kole čísle diele dome bode okrese obvode dni mesiaci",
        "adjectives": "ého gen ému dat om loc ým ins ej fem ých plural ý masc á nom_f ú acc_f é neut",
    },
    "pl": {
        "gen": "z ze do od bez u według podczas około obok końca końcu końcem początku początkiem połowie",
        "loc": "w we na o po przy",
        "dat": "ku przeciw",
        "nouns": "piętrze mieście kole tomie punkcie akcie rozdziale kwartale",
        "adjectives": "ego gen emu dat ym loc ej fem ych plural ą acc_f",
    },
}


def _form(lang, before, noun):
    """The form of the ordinal before ``noun``, guessed from the preposition and the endings."""
    rules = _AGREE[lang]
    before, noun = before.strip().lower(), noun.lower()
    pairs = rules["adjectives"].split()
    for end, form in zip(pairs[::2], pairs[1::2], strict=True):
        if noun.endswith(end) and len(noun) > len(end) + 1:
            return form
    place = noun.endswith(("iště", "išti", "isko", "isku", "iska"))
    if before in rules["gen"].split():
        return "gen" if place or noun.endswith(("a", "u", "í", "ia", "dne")) else "fem"
    if before in rules["dat"].split():
        return "dat" if place or noun.endswith(("u", "í", "iu")) else "fem"
    if noun.endswith("ch"):
        return "plural"
    if before in rules["loc"].split():
        if noun.endswith("u"):
            return "acc_f" if before == "na" and lang != "pl" else "loc"
        if noun.endswith(("í", "išti", "isku")) or noun in rules["nouns"].split():
            return "loc"
        if noun.endswith(("e", "ě", "i")):
            return "neut" if noun.endswith(("iště", "sce")) else "fem"
    if noun.endswith(("o", "í", "iště", "sce", "ie")):
        return "neut"
    if noun.endswith("y"):
        return "fem"
    if noun.endswith(("u", "ę")):
        return "acc_f"
    return "nom_f" if noun.endswith(("a", "e", "ě")) else "masc"


def _before_noun(text, lang, words):
    """Czech, Slovak and Polish "ve 20. století", "v 19. a 20. století"."""
    joined = r"(?:\s*(?:a|i|až|až do|nebo|alebo|lub|oraz|do|[-–])\s*)"

    def said(m):
        form = _form(lang, m.group(1) or "", m.group(3))
        return (m.group(1) or "") + re.sub(
            r"(\d+)\.", lambda n: _ordinal(int(n.group(1)), lang, words, form) or n.group(), m.group(2)
        )

    return re.sub(
        rf"(\b[^\W\d]+\s+)?(?<![\d.,])(\d{{1,3}}\.(?:{joined}\d{{1,3}}\.)*)(?={joined}?\s+({_LOWER}+))", said, text
    )


_HOURS = {  # hours that differ from the plain number
    "ca": {1: "una", 2: "dues", 21: "vint-i-una", 22: "vint-i-dues"},
    "cs": {1: "jedna", 2: "dvě"},
    "de": {1: "ein"},
    "es": {1: "una", 21: "veintiuna"},
    "fr": {1: "une", 21: "vingt et une"},
    "it": {1: "una"},
    "pt": {1: "uma", 2: "duas", 21: "vinte e uma", 22: "vinte e duas"},
    "ko": dict(enumerate(["한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉", "열", "열한", "열두"], 1)),
}
_CLOCK = {  # between the hour and the minutes, after the minutes
    "de": (" Uhr ", ""),
    "fr": (" heures ", ""),
    "it": (" e ", ""),
    "ja": ("時", "分"),
    "ko": (" 시 ", " 분"),
    "pt": (" e ", ""),
    "ro": (" și ", ""),
    "th": ("นาฬิกา", "นาที"),
    "vi": (" giờ ", ""),
}


def _clock(text, lang, words):
    """17:45 and, where the text says it is a time, 17.45."""
    between, after = _CLOCK.get(lang, (" ", ""))

    def time(m):
        before, h, mm = m.group(1) or "", int(m.group(2)), int(m.group(3))
        if lang in ("pl", "sk"):
            loc = re.fullmatch(r"(?:o|do|od|po|przed|pred|około)\s+", before, re.IGNORECASE)
            form = "fem" if loc else {"pl": "nom_f"}.get(lang)
            hour = (_ordinal(h, lang, words, form) if form and h else None) or words(h)
        else:
            hour = _HOURS.get(lang, {}).get(h) or words(h)
        sep = " heure " if lang == "fr" and h < 2 else between
        if mm:
            zero = words(0) + " " if mm < 10 and between == " " else ""
            return f"{before}{hour}{sep}{zero}{words(mm)}{after}"
        if lang in ("be", "ru"):
            return f"{before}{hour} {words(0)} {words(0)}"
        if lang == "cs":
            return f"{before}{hour} {'hodina' if h == 1 else 'hodiny' if 2 <= h <= 4 else 'hodin'}"
        return f"{before}{hour}{sep.rstrip() if lang in ('de', 'fr', 'ja', 'ko', 'th', 'vi') else ''}"

    unit = {"de": r"(?:\s*Uhr\b)?", "cs": r"(?:\s*(?:hodin[ay]?|hod\.|h)(?!\w))?", "fr": r"(?:\s*(?:heures?|h)\b)?"}
    tail = unit.get(lang, "")
    before = r"(\b(?:o|do|od|po|przed|pred|około)\s+)?" if lang in ("pl", "sk") else "()"
    text = re.sub(rf"(?i){before}(?<![\d:.,])([01]?\d|2[0-4]):([0-5]\d)(?![\d:]){tail}", time, text)
    if lang == "de":
        text = re.sub(r"()(?<![\d.,])([01]?\d|2[0-4])\.([0-5]\d)\s*Uhr\b", time, text)
    elif lang == "fr":
        text = re.sub(r"()(?<![\d.,])([01]?\d|2[0-4])\s?h\s?([0-5]\d)\b", time, text)
    elif lang in ("da", "fi", "no", "sv"):
        text = re.sub(r"(?i)(\b(?:kl\.?|klo|klokken|klockan)\s*)([01]?\d|2[0-4])\.([0-5]\d)(?![\d.])", time, text)
    return re.sub(r"(?<=\d):(?=\d)", " ", text)


_POINT = {"ar": "فاصلة", "tr": "virgül", "vi": "phẩy"}


def _decimal(whole, frac, lang, words):
    n = int(whole)
    zeros = len(frac) - len(frac.lstrip("0"))
    tail = " ".join([words(0)] * min(zeros, len(frac) - 1) + [words(int(frac))])
    if lang in _POINT:
        return f"{words(n)} {_POINT[lang]} {tail}"
    if lang in ("cs", "sk"):
        ones = {"cs": {1: "jedna", 2: "dvě"}, "sk": {1: "jedna", 2: "dve"}}[lang]
        few, many = ("celé", "celých")
        point = "celá" if n == 1 or (n == 0 and lang == "cs") else few if 2 <= n <= 4 else many
        return f"{ones.get(n) or words(n)} {point} {tail}"
    return words(float(f"{n}.{frac}"))


_CENTURY_YEARS = frozenset(("da", "de", "nl", "no", "sv"))


def _integer(m, lang, words):
    digits = m.group()
    if len(digits) > 4300:  # Python's limit for int()
        return digits
    n = int(digits)
    if lang in _CENTURY_YEARS and len(digits) == 4 and 1100 <= n < 2000:
        if lang == "sv":
            return f"{words(n // 100)}hundra{words(n % 100) if n % 100 else ''}"
        return words(n, to="year")
    return words(n)


def dates_and_groups(text, lang):
    return _numeric_dates(_grouped(text, lang), lang)


def spoken(text, lang, words, czech=None):
    """``words(n, **kw)`` is num2words in the language of the text, ``czech`` the module omnivoice_czech."""
    text = dates_and_groups(text, lang)
    if lang == "cs":
        text = czech.abbreviations(text, lambda n, form: _ordinal(n, lang, words, form))
    text = _clock(text, lang, words)
    text = _dates(text, lang, words)
    text = _marked_ordinals(text, lang, words)
    if lang == "cs":
        text = czech.numbers(text, words, lambda whole, frac: _decimal(whole, frac, lang, words))
    if lang in _AFTER:
        text = _genitives(text, lang, words)
    text = re.sub(
        r"(?<![\d.,])(\d+)[.,](\d+)(?![.,]?\d)", lambda m: _decimal(m.group(1), m.group(2), lang, words), text
    )
    text = re.sub(r"(?<=\d)[.](?=\d)", " ", text)
    return re.sub(r"\d+", lambda m: _integer(m, lang, words), text)
