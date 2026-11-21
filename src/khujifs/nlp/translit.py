import re

# Rule-based romanized-Bangla (Banglish) to Bangla-script converter.
# Approximate by design: Banglish has no standard spelling, so this will make mistakes.

_CONS3 = {"kkh": "ক্ষ", "ksh": "ক্ষ", "chh": "ছ"}
_CONS2 = {
    "kh": "খ", "gh": "ঘ", "ch": "চ", "jh": "ঝ", "th": "থ",
    "dh": "ধ", "ph": "ফ", "bh": "ভ", "sh": "শ", "gy": "জ্ঞ",
}
_CONS1 = {
    "k": "ক", "g": "গ", "c": "চ", "j": "জ", "z": "জ", "t": "ত", "d": "দ",
    "n": "ন", "p": "প", "f": "ফ", "b": "ব", "v": "ভ", "m": "ম", "r": "র",
    "l": "ল", "s": "স", "h": "হ", "y": "য়", "w": "ওয়", "q": "ক", "x": "ক্স",
}
_VOWEL2 = {"ee", "oo"}
_VOWEL1 = {"a", "i", "u", "e", "o"}

# vowel sign used after a consonant ("o" is the inherent vowel, so it has no sign)
_SIGN = {"a": "া", "i": "ি", "ee": "ী", "u": "ু", "oo": "ূ", "e": "ে", "o": ""}
# independent vowel letters (used at the start of a word or right after another vowel)
_INDEP = {"a": "আ", "i": "ই", "ee": "ঈ", "u": "উ", "oo": "ঊ", "e": "এ"}

HASANTA = "্"


def _convert_word(word: str) -> str:
    w = word.lower()
    out: list[str] = []
    prev = "start"  # one of: start, consonant, vowel
    i = 0

    def add_consonant(token: str) -> None:
        nonlocal prev
        if prev == "consonant":
            out.append(HASANTA)  # join adjacent consonants into a conjunct
        out.append(token)
        prev = "consonant"

    def add_vowel(key: str) -> None:
        nonlocal prev
        if prev == "consonant":
            out.append(_SIGN[key])
        elif key == "o":
            out.append("ও" if prev == "vowel" else "অ")
        else:
            out.append(_INDEP[key])
        prev = "vowel"

    while i < len(w):
        if w[i:i + 3] in _CONS3:
            add_consonant(_CONS3[w[i:i + 3]])
            i += 3
        elif w[i:i + 2] == "ng":
            out.append("ং")
            prev = "vowel"
            i += 2
        elif w[i:i + 2] in _CONS2:
            add_consonant(_CONS2[w[i:i + 2]])
            i += 2
        elif w[i:i + 2] in _VOWEL2:
            add_vowel(w[i:i + 2])
            i += 2
        elif w[i] in _CONS1:
            add_consonant(_CONS1[w[i]])
            i += 1
        elif w[i] in _VOWEL1:
            add_vowel(w[i])
            i += 1
        else:
            out.append(w[i])
            prev = "start"
            i += 1
    return "".join(out)


def to_bangla(text: str) -> str:
    """Convert runs of Latin letters to Bangla script; Bangla text is left unchanged."""
    return re.sub(r"[A-Za-z]+", lambda m: _convert_word(m.group(0)), text)


def expand_query(text: str) -> str:
    """Original query followed by its Bangla-script version (if different)."""
    converted = to_bangla(text)
    return text if converted == text else f"{text} {converted}"
