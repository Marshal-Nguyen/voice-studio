import importlib.util
from pathlib import Path

import pytest

_path = Path(__file__).resolve().parents[1] / "src" / "mimvox_engine" / "backends" / "omnivoice_text.py"
_spec = importlib.util.spec_from_file_location("omnivoice_text_under_test", _path)
text = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(text)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("м+ука и мук+а", "му́ка и мука́"),
        ("мука́ и му́ка", "мука́ и му́ка"),
        ("з+амок и замо́к", "за́мок и замо́к"),
        ("+орган и орг+ан", "о́рган и орга́н"),
        ("ЗАМ+ОК", "замо́к"),
        ("м+у́ка", "му́ка"),
        ("Москва, ООН и мука", "Москва, ООН и мука"),
    ],
)
def test_chatterbox_receives_russian_stress_as_combining_acute(raw, expected):
    assert text.normalize(raw, "ru", backend="chatterbox") == expected


@pytest.mark.skipif(text._n2w is None, reason="num2words is not installed")
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("5 м+арта", "пятого ма́рта"),
        ("5 ма́рта 2026 г.", "пятого ма́рта две тысячи двадцать шестого года."),
        ("5 М+АРТА", "пятого ма́рта"),
        ("глава́ XII", "глава́ двенадцать"),
        ("Глав+а XII", "Глава́ двенадцать"),
    ],
)
def test_chatterbox_reads_dates_and_roman_numerals_after_a_marked_word(raw, expected):
    assert text.normalize(raw, "ru", backend="chatterbox") == expected


@pytest.mark.skipif(text._n2w is None, reason="num2words is not installed")
@pytest.mark.parametrize("backend", [None, "chatterbox"])
@pytest.mark.parametrize(
    ("raw", "lang", "spoken"),
    [
        ("5А класс", "ru", "пять А класс"),
        ("дом 12А", "ru", "дом двенадцать А"),
        ("Ту-154А", "ru", "Ту-сто пятьдесят четыре А"),
        ("КАМАЗ5 и СО2", "ru", "КАМАЗ пять и СО два"),
        ("5А клас", "uk", "п'ять А клас"),
        ("5А клас", "be", "пяць А клас"),
    ],
)
def test_a_capital_beside_a_number_is_not_a_stress_mark(raw, lang, spoken, backend):
    assert text.normalize(raw, lang, backend=backend) == spoken


def test_one_capital_vowel_is_a_stress_mark_but_not_in_a_name():
    raw = "ЗамОк и мУка, а МинОбороны, УкрОборонПром и ЗАМ+ок"
    assert text.normalize(raw, "ru", backend="chatterbox") == "Замо́к и му́ка, а МинОбороны, УкрОборонПром и Замо́к"
    assert text.normalize(raw, "ru") == "ЗамОк и мУка, а МинОбороны, УкрОборонПром и ЗамОк"


@pytest.mark.parametrize(
    ("raw", "spoken"),
    [
        ("зАмок замОк зам+ок замо́к", "за́мок замо́к замо́к замо́к"),
        ("м+у́ка і ЗАМ+ОК", "му́ка і замо́к"),
        ("клас 5А", "клас п'ять А"),
    ],
)
def test_holostts_gets_every_kind_of_mark_as_an_acute(raw, spoken):
    assert text.normalize(raw, "uk", backend="holos") == spoken


@pytest.mark.parametrize("lang", ["uk", "ru", "be"])
def test_a_marked_word_in_capitals_keeps_its_mark(lang):
    assert text.normalize("ЗАМ+ОК", lang) == "замОк"
    assert text.normalize("+О", lang) == "О"


@pytest.mark.skipif(text._n2w is None, reason="num2words is not installed")
@pytest.mark.parametrize(
    ("raw", "lang", "spoken"),
    [
        ("5 тр+авня", "uk", "п'ятого трАвня"),
        ("п+ісля 5 днів", "uk", "пІсля п'яти днів"),
        ("2026 р+оку", "uk", "дві тисячі двадцять шостого рОку"),
        ("2026 рОку", "uk", "дві тисячі двадцять шостого рОку"),
        ("у 2026 р+оці", "uk", "у дві тисячі двадцять шостому рОці"),
        ("XX стол+ітті", "uk", "двадцятому столІтті"),
        ("р+оку 2026 р. і р+ік", "uk", "рОку дві тисячі двадцять шостого року і рІк"),
        ("2026 г+ода", "ru", "две тысячи двадцать шестого гОда"),
        ("2026 г+од", "ru", "две тысячи двадцать шестой гОд"),
        ("2026 г+ода", "be", "дзве тысячы дваццаць шостага гОда"),
    ],
)
def test_a_marked_word_beside_a_number_keeps_the_grammar(raw, lang, spoken):
    assert text.normalize(raw, lang) == spoken


def test_a_long_text_keeps_all_its_marks():
    said = text.normalize("Зам+ок стоїть тут. Р+ука болить! " * 500, "uk")
    assert said.count("ЗамОк") == said.count("РУка") == 500
    assert " ".join(said.split()) == said


def test_marks_are_gone_in_other_cyrillic_languages_and_a_plus_between_latin_words_stays():
    assert text.normalize("п+ара и па́ра", "bg") == "пара и пара"
    assert text.normalize("A+E", "es") == "A+E"


@pytest.mark.parametrize("lang", ["en", "de", "uk", "zh"])
def test_phonemes_keep_their_stress_digits(lang):
    for group in ("[B EY1 S]", "[M UW1 K AH0]", "[OW1]"):
        assert group in text.normalize(f"A {group}, {group}", lang)


@pytest.mark.skipif(text._n2w is None, reason="num2words is not installed")
def test_other_brackets_are_read():
    assert text.normalize("[CO2] [12]", "en") == "[COtwo] [twelve]"


def test_chatterbox_keeps_the_turkish_i_without_a_dot():
    assert (
        text.normalize("IŞIK, KAPI, İstanbul ve Iğdır", "tr", backend="chatterbox") == " ıŞıK, KAPı, istanbul ve ığdır"
    )
    assert text.normalize("IŞIK", "tr") == "IŞIK"


def test_chatterbox_stress_is_specific_to_russian_and_to_that_backend():
    assert text.normalize("м+ука и мука́", "ru") == "мУка и мукА"
    assert text.normalize("м+ука и мука́", "ru", backend="dots") == "мУка и мукА"
    assert text.normalize("café", "en", backend="chatterbox") == "café"


@pytest.mark.parametrize(
    ("raw", "lang", "spoken"),
    [
        ("8–15 people", "en", "8 to 15 people"),
        ("8 — 15", "en", "8 to 15"),
        ("8–15 людей", "uk", "від 8 до 15 людей"),
        ("8–15 Personen", "de", "8 bis 15 Personen"),
        ("8–15", "ja", "8–15"),
        ("2024-11-29", "en", "2024-11-29"),
    ],
)
def test_a_range_of_numbers_is_read_as_a_range(raw, lang, spoken):
    assert text._ranges(raw, lang) == spoken


@pytest.mark.skipif(text._n2w is None, reason="num2words is not installed")
def test_spelled_numbers_have_no_commas():
    assert text.normalize("at 8,850 metres, 8–15 people", "en") == (
        "at eight thousand eight hundred and fifty metres, eight to fifteen people"
    )


needs_num2words = pytest.mark.skipif(text._n2w is None, reason="num2words is not installed")


@needs_num2words
@pytest.mark.parametrize(
    ("raw", "lang", "spoken"),
    [
        ("V roce 2026. Potom", "cs", "V roce dva tisíce dvacet šest. Potom"),
        ("Es war 28. Dann", "de", "Es war achtundzwanzig. Dann"),
        ("Fue en 2026. Luego", "es", "Fue en dos mil veintiséis. Luego"),
        ("C'était en 1998. Puis", "fr", "C'était en mille neuf cent quatre-vingt-dix-huit. Puis"),
        ("Это 2026. Потом", "ru", "Это две тысячи двадцать шесть. Потом"),
        ("번호는 28. A", "ko", "번호는 이십팔. A"),
    ],
)
def test_a_number_that_ends_a_sentence_is_read_whole(raw, lang, spoken):
    assert text.normalize(raw, lang) == spoken


@needs_num2words
@pytest.mark.parametrize(
    ("raw", "lang", "spoken"),
    [
        ("28. října 1918", "cs", "dvacátého osmého října tisíc devětset osmnáct"),
        ("28.10.2026", "cs", "dvacátého osmého října dva tisíce dvacet šest"),
        ("2026-10-21", "sk", "dvadsiateho prvého októbra dvetisícdvadsaťšesť"),
        ("28 października 1918 roku", "pl", "dwudziestego ósmego października tysiąc dziewięćset osiemnastego roku"),
        ("w 2026 r. Potem", "pl", "w dwa tysiące dwudziestym szóstym roku. Potem"),
        ("28 октября 1918 г.", "ru", "двадцать восьмого октября тысяча девятьсот восемнадцатого года."),
        ("28.10.2026", "uk", "двадцять восьмого жовтня дві тисячі двадцять шостого року"),
        ("am 28. Oktober 1918", "de", "am achtundzwanzigsten Oktober neunzehnhundertachtzehn"),
        ("vom 3. bis 5. Mai", "de", "vom dritten bis fünften Mai"),
        ("1er janvier", "fr", "premier janvier"),
        ("2026. október 28-án", "hu", "kétezer-huszonhat október huszonnyolcadikán"),
        ("28 oktober 1918", "sv", "tjugoåttonde oktober nittonhundraarton"),
        ("28/10/2026", "ca", "vint-i-vuit d'octubre de dos mil vint-i-sis"),
        ("10/28/2026", "en", "October twenty-eighth, twenty twenty-six"),
        ("28/10/2026", "bg", "28/10/2026"),
    ],
)
def test_a_date_is_read_as_a_date(raw, lang, spoken):
    assert text.normalize(raw, lang) == spoken


@needs_num2words
@pytest.mark.parametrize(
    ("raw", "lang", "spoken"),
    [
        ("v 17:45 a v 9:00", "cs", "v sedmnáct čtyřicet pět a v devět hodin"),
        ("um 17:45 Uhr", "de", "um siebzehn Uhr fünfundvierzig"),
        ("à 1h05", "fr", "à une heure cinq"),
        ("o 17:45", "pl", "o siedemnastej czterdzieści pięć"),
        ("17:45", "ja", "十七時四十五分"),
        ("о 0:39", "uk", "о нуль тридцять дев'ять"),
        ("3:2", "cs", "tři dva"),
    ],
)
def test_a_time_is_read_without_the_colon(raw, lang, spoken):
    assert text.normalize(raw, lang) == spoken


@needs_num2words
@pytest.mark.parametrize(
    ("raw", "lang", "spoken"),
    [
        ("4,5", "cs", "čtyři celé pět"),
        ("2,05", "tr", "iki virgül sıfır beş"),
        ("4,5", "vi", "bốn phẩy năm"),
        ("1.250.000", "de", "eine Million zweihundertfünfzigtausend"),
        ("3.500", "es", "tres mil quinientos"),
        ("2.0.1", "cs", "dva nula jedna"),
        ("10–20 людей", "uk", "від десяти до двадцяти людей"),
        ("10–21 osób", "pl", "od dziesięciu do dwudziestu jeden osób"),
        ("the 1990s", "en", "the nineteen nineties"),
    ],
)
def test_decimals_groups_and_ranges(raw, lang, spoken):
    assert text.normalize(raw, lang) == spoken


@needs_num2words
@pytest.mark.parametrize(
    ("raw", "lang", "spoken"),
    [
        ("ve 20. století", "cs", "ve dvacátém století"),
        ("v 19. a 20. století", "cs", "v devatenáctém a dvacátém století"),
        ("ve 3. patře", "cs", "ve třetím patře"),
        ("do 9. třídy", "cs", "do deváté třídy"),
        ("7. kapitolu", "cs", "sedmou kapitolu"),
        ("po 2. světové válce", "cs", "po druhé světové válce"),
        ("5.–7. května", "cs", "pátého–sedmého května"),
        ("do 9. triedy", "sk", "do deviatej triedy"),
        ("do 3. klasy", "pl", "do trzeciej klasy"),
        ("im 20. Jahrhundert", "de", "im zwanzigsten Jahrhundert"),
        ("det 20. århundrede", "da", "det tyvende århundrede"),
        ("le 20e siècle", "fr", "le vingtième siècle"),
        ("3-я глава", "ru", "третья глава"),
        ("0. abc", "pl", "zero. abc"),
    ],
)
def test_an_ordinal_agrees_with_its_noun(raw, lang, spoken):
    assert text.normalize(raw, lang) == spoken


@needs_num2words
@pytest.mark.parametrize(
    ("raw", "spoken"),
    [
        ("stojí 799 Kč.", "stojí sedmset devadesát devět korun."),
        ("stojí 49,90 Kč", "stojí čtyřicet devět korun devadesát haléřů"),
        ("1,5 mil. Kč", "jedna celá pět milionu korun"),
        ("1 Kč, 2 Kč, 5 Kč", "jedna koruna, dvě koruny, pět korun"),
        ("rychlostí 130 km/h", "rychlostí sto třicet kilometrů za hodinu"),
        ("byt 80 m² za 120 Kč/m²", "byt osmdesát metrů čtverečních za sto dvacet korun za metr čtvereční"),
        ("do 5 km", "do pěti kilometrů"),
        ("od 10 do 20 %", "od deseti do dvaceti procent"),
        ("je -5 °C", "je mínus pět stupňů Celsia"),
        ("přišel v 10 s kamarádem", "přišel v deset s kamarádem"),
        ("v ul. Dlouhé č. 12", "v ulici Dlouhé číslo dvanáct"),
        ("pravítko atd.", "pravítko a tak dále."),
        ("pravítko atd. a jděte", "pravítko a tak dále a jděte"),
        ("např. jablka", "například jablka"),
        ("firma Novák s. r. o.", "firma Novák es er ó."),
        ("na nám. Míru", "na náměstí Míru"),
        ("řekl nám. Míra odešel", "řekl nám. Míra odešel"),
        ("u dr. Nováka", "u doktora Nováka"),
        ("přišla prof. Nováková", "přišla profesorka Nováková"),
        ("socha sv. Václava", "socha svatého Václava"),
        ("2 knihy a 2 roky", "dvě knihy a dva roky"),
        ("2 nové knihy, 2 velká okna, 1 kniha, 1 okno", "dvě nové knihy, dvě velká okna, jedna kniha, jedno okno"),
        ("ve 2 městech, před 5 lety", "ve dvou městech, před pěti lety"),
        ("Karel IV. založil", "Karel čtvrtý založil"),
        ("ve XX. století", "ve dvacátém století"),
    ],
)
def test_czech_units_abbreviations_and_gender(raw, spoken):
    assert text.normalize(raw, "cs") == spoken
