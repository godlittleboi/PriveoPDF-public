"""Tesseract language models: code validation and display names.

A model is a file ``<code>.traineddata`` of the system package
``tesseract-ocr-<code>`` (Debian/Ubuntu). PriveoPDF proposes every installed
model; it never bundles nor downloads one. ``OCR_BASELINE_LANGUAGES`` stay
visible in the tool even when absent, with the command that installs them.

The code reaches a file name and the native engine: it is validated before any
use. ``osd`` (orientation) and ``equ`` (equations) are not languages.
"""

from __future__ import annotations

import re
from pathlib import Path

OCR_BASELINE_LANGUAGES: tuple[str, ...] = ("eng", "fra", "spa")
OCR_MAX_SELECTED_LANGUAGES = 3
# Only these codes can cross the worker boundary as automatic suggestions.
OCR_SUGGESTION_GROUPS = (
    ("eng", "fra", "deu", "spa", "ita", "por", "nld", "pol", "ron"),
    ("ara", "rus", "ukr"),
    ("jpn", "chi_sim"),
)
OCR_SUGGESTION_LANGUAGES = tuple(code for group in OCR_SUGGESTION_GROUPS for code in group)
_MODEL_CODE = re.compile(r"^[a-z]{3}(_[a-z]+)*$")
_NOT_LANGUAGES = frozenset({"osd", "equ"})

# Debian/Ubuntu `tesseract-ocr-<code>` packages: (French, English, Spanish).
# Scripts (`script/*`) and legacy `frk` are left out: not offered as languages.
OCR_LANGUAGE_NAMES: dict[str, tuple[str, str, str]] = {
    "afr": ("Afrikaans", "Afrikaans", "Afrikáans"),
    "amh": ("Amharique", "Amharic", "Amárico"),
    "ara": ("Arabe", "Arabic", "Árabe"),
    "asm": ("Assamais", "Assamese", "Asamés"),
    "aze": ("Azéri", "Azerbaijani", "Azerí"),
    "aze_cyrl": ("Azéri (cyrillique)", "Azerbaijani (Cyrillic)", "Azerí (cirílico)"),
    "bel": ("Biélorusse", "Belarusian", "Bielorruso"),
    "ben": ("Bengali", "Bengali", "Bengalí"),
    "bod": ("Tibétain", "Tibetan", "Tibetano"),
    "bos": ("Bosnien", "Bosnian", "Bosnio"),
    "bre": ("Breton", "Breton", "Bretón"),
    "bul": ("Bulgare", "Bulgarian", "Búlgaro"),
    "cat": ("Catalan", "Catalan", "Catalán"),
    "ceb": ("Cebuano", "Cebuano", "Cebuano"),
    "ces": ("Tchèque", "Czech", "Checo"),
    "chi_sim": ("Chinois simplifié", "Chinese (Simplified)", "Chino simplificado"),
    "chi_sim_vert": (
        "Chinois simplifié (vertical)",
        "Chinese (Simplified, vertical)",
        "Chino simplificado (vertical)",
    ),
    "chi_tra": ("Chinois traditionnel", "Chinese (Traditional)", "Chino tradicional"),
    "chi_tra_vert": (
        "Chinois traditionnel (vertical)",
        "Chinese (Traditional, vertical)",
        "Chino tradicional (vertical)",
    ),
    "chr": ("Cherokee", "Cherokee", "Cheroqui"),
    "cos": ("Corse", "Corsican", "Corso"),
    "cym": ("Gallois", "Welsh", "Galés"),
    "dan": ("Danois", "Danish", "Danés"),
    "deu": ("Allemand", "German", "Alemán"),
    "div": ("Maldivien", "Dhivehi", "Maldivo"),
    "dzo": ("Dzongkha", "Dzongkha", "Dzongkha"),
    "ell": ("Grec", "Greek", "Griego"),
    "eng": ("Anglais", "English", "Inglés"),
    "enm": ("Moyen anglais", "Middle English", "Inglés medio"),
    "epo": ("Espéranto", "Esperanto", "Esperanto"),
    "est": ("Estonien", "Estonian", "Estonio"),
    "eus": ("Basque", "Basque", "Euskera"),
    "fao": ("Féroïen", "Faroese", "Feroés"),
    "fas": ("Persan", "Persian", "Persa"),
    "fil": ("Filipino", "Filipino", "Filipino"),
    "fin": ("Finnois", "Finnish", "Finés"),
    "fra": ("Français", "French", "Francés"),
    "frm": ("Moyen français", "Middle French", "Francés medio"),
    "fry": ("Frison occidental", "Western Frisian", "Frisón occidental"),
    "gla": ("Gaélique écossais", "Scottish Gaelic", "Gaélico escocés"),
    "gle": ("Irlandais", "Irish", "Irlandés"),
    "glg": ("Galicien", "Galician", "Gallego"),
    "grc": ("Grec ancien", "Ancient Greek", "Griego antiguo"),
    "guj": ("Gujarati", "Gujarati", "Guyaratí"),
    "hat": ("Créole haïtien", "Haitian Creole", "Criollo haitiano"),
    "heb": ("Hébreu", "Hebrew", "Hebreo"),
    "hin": ("Hindi", "Hindi", "Hindi"),
    "hrv": ("Croate", "Croatian", "Croata"),
    "hun": ("Hongrois", "Hungarian", "Húngaro"),
    "hye": ("Arménien", "Armenian", "Armenio"),
    "iku": ("Inuktitut", "Inuktitut", "Inuktitut"),
    "ind": ("Indonésien", "Indonesian", "Indonesio"),
    "isl": ("Islandais", "Icelandic", "Islandés"),
    "ita": ("Italien", "Italian", "Italiano"),
    "ita_old": ("Italien ancien", "Italian (old)", "Italiano antiguo"),
    "jav": ("Javanais", "Javanese", "Javanés"),
    "jpn": ("Japonais", "Japanese", "Japonés"),
    "jpn_vert": ("Japonais (vertical)", "Japanese (vertical)", "Japonés (vertical)"),
    "kan": ("Kannada", "Kannada", "Canarés"),
    "kat": ("Géorgien", "Georgian", "Georgiano"),
    "kat_old": ("Géorgien ancien", "Georgian (old)", "Georgiano antiguo"),
    "kaz": ("Kazakh", "Kazakh", "Kazajo"),
    "khm": ("Khmer", "Khmer", "Jemer"),
    "kir": ("Kirghize", "Kyrgyz", "Kirguís"),
    "kmr": ("Kurde (kurmandji)", "Kurdish (Kurmanji)", "Kurdo (kurmanji)"),
    "kor": ("Coréen", "Korean", "Coreano"),
    "kor_vert": ("Coréen (vertical)", "Korean (vertical)", "Coreano (vertical)"),
    "lao": ("Lao", "Lao", "Lao"),
    "lat": ("Latin", "Latin", "Latín"),
    "lav": ("Letton", "Latvian", "Letón"),
    "lit": ("Lituanien", "Lithuanian", "Lituano"),
    "ltz": ("Luxembourgeois", "Luxembourgish", "Luxemburgués"),
    "mal": ("Malayalam", "Malayalam", "Malabar"),
    "mar": ("Marathi", "Marathi", "Maratí"),
    "mkd": ("Macédonien", "Macedonian", "Macedonio"),
    "mlt": ("Maltais", "Maltese", "Maltés"),
    "mon": ("Mongol", "Mongolian", "Mongol"),
    "mri": ("Maori", "Maori", "Maorí"),
    "msa": ("Malais", "Malay", "Malayo"),
    "mya": ("Birman", "Burmese", "Birmano"),
    "nep": ("Népalais", "Nepali", "Nepalí"),
    "nld": ("Néerlandais", "Dutch", "Neerlandés"),
    "nor": ("Norvégien", "Norwegian", "Noruego"),
    "oci": ("Occitan", "Occitan", "Occitano"),
    "ori": ("Odia", "Odia", "Oriya"),
    "pan": ("Pendjabi", "Punjabi", "Punyabí"),
    "pol": ("Polonais", "Polish", "Polaco"),
    "por": ("Portugais", "Portuguese", "Portugués"),
    "pus": ("Pachto", "Pashto", "Pastún"),
    "que": ("Quechua", "Quechua", "Quechua"),
    "ron": ("Roumain", "Romanian", "Rumano"),
    "rus": ("Russe", "Russian", "Ruso"),
    "san": ("Sanskrit", "Sanskrit", "Sánscrito"),
    "sin": ("Cingalais", "Sinhala", "Cingalés"),
    "slk": ("Slovaque", "Slovak", "Eslovaco"),
    "slv": ("Slovène", "Slovenian", "Esloveno"),
    "snd": ("Sindhi", "Sindhi", "Sindi"),
    "spa": ("Espagnol", "Spanish", "Español"),
    "spa_old": ("Espagnol ancien", "Spanish (old)", "Español antiguo"),
    "sqi": ("Albanais", "Albanian", "Albanés"),
    "srp": ("Serbe", "Serbian", "Serbio"),
    "srp_latn": ("Serbe (latin)", "Serbian (Latin)", "Serbio (latino)"),
    "sun": ("Soundanais", "Sundanese", "Sundanés"),
    "swa": ("Swahili", "Swahili", "Suajili"),
    "swe": ("Suédois", "Swedish", "Sueco"),
    "syr": ("Syriaque", "Syriac", "Siríaco"),
    "tam": ("Tamoul", "Tamil", "Tamil"),
    "tat": ("Tatar", "Tatar", "Tártaro"),
    "tel": ("Télougou", "Telugu", "Telugu"),
    "tgk": ("Tadjik", "Tajik", "Tayiko"),
    "tha": ("Thaï", "Thai", "Tailandés"),
    "tir": ("Tigrigna", "Tigrinya", "Tigriña"),
    "ton": ("Tongien", "Tongan", "Tongano"),
    "tur": ("Turc", "Turkish", "Turco"),
    "uig": ("Ouïghour", "Uyghur", "Uigur"),
    "ukr": ("Ukrainien", "Ukrainian", "Ucraniano"),
    "urd": ("Ourdou", "Urdu", "Urdu"),
    "uzb": ("Ouzbek", "Uzbek", "Uzbeko"),
    "uzb_cyrl": ("Ouzbek (cyrillique)", "Uzbek (Cyrillic)", "Uzbeko (cirílico)"),
    "vie": ("Vietnamien", "Vietnamese", "Vietnamita"),
    "yid": ("Yiddish", "Yiddish", "Yidis"),
    "yor": ("Yoruba", "Yoruba", "Yoruba"),
}


def is_ocr_language_code(code: object) -> bool:
    """A Tesseract model code usable as a language: strict shape, never a path."""

    return (
        type(code) is str
        and len(code) <= 16
        and _MODEL_CODE.match(code) is not None
        and code not in _NOT_LANGUAGES
    )


def validate_ocr_languages(languages: object) -> tuple[str, ...]:
    """One to three distinct language codes; the caller checks installation."""

    if (
        not isinstance(languages, (list, tuple))
        or not 1 <= len(languages) <= OCR_MAX_SELECTED_LANGUAGES
        or any(not is_ocr_language_code(code) for code in languages)
        or len(set(languages)) != len(languages)
    ):
        raise ValueError("OCR languages must be one to three distinct model codes")
    return tuple(languages)


def install_command(code: str) -> str:
    """The command that installs a model; Debian writes ``chi-sim``, not ``chi_sim``."""

    if not is_ocr_language_code(code):
        raise ValueError("invalid OCR model code")
    return "sudo apt install tesseract-ocr-" + code.replace("_", "-")


def ocr_language_name(code: str, locale: str) -> str:
    """Display name in the interface language; the code itself when unknown."""

    names = OCR_LANGUAGE_NAMES.get(code)
    if names is None:
        return code
    return names[{"fr": 0, "es": 2}.get(locale, 1)]


def installed_ocr_languages(tessdata: Path, locale: str = "fr") -> tuple[str, ...]:
    """Codes of the installed models: baseline languages first (contract order),
    then the others sorted by their display name."""

    try:
        files = tuple(tessdata.glob("*.traineddata"))
    except OSError:
        return ()
    installed = {
        path.name[: -len(".traineddata")]
        for path in files
        if path.is_file() and is_ocr_language_code(path.name[: -len(".traineddata")])
    }
    baseline = tuple(code for code in OCR_BASELINE_LANGUAGES if code in installed)
    others = sorted(
        installed - set(OCR_BASELINE_LANGUAGES), key=lambda c: ocr_language_name(c, locale)
    )
    return (*baseline, *others)
