import re
import unicodedata
from dataclasses import dataclass

from khujifs.retrieval.keyword import _tokenize

SEARCH, LOCATE, DELETE, MOVE, COPY, UNKNOWN = (
    "SEARCH", "LOCATE", "DELETE", "MOVE", "COPY", "UNKNOWN",
)
UNSUPPORTED = "UNSUPPORTED"  # recognised verb with no implementation yet

# intent -> (exact tokens, Bangla-script prefixes, phrases padded with spaces)
VERBS = {
    DELETE: (
        {"delete", "remove", "erase", "trash", "discard", "muche", "mushe", "mucho", "muchho"},
        ("মুছ", "মোছ", "ডিলিট", "রিমুভ"),
        (" recycle bin ", " fele dao ", " fele din ", " throw away "),
    ),
    MOVE: (
        {"move", "relocate", "shift", "soriye", "sorao", "shorao", "soraw"},
        ("মুভ", "সরা", "সরিয়"),
        (),
    ),
    COPY: ({"copy", "copi"}, ("কপি",), ()),
    UNSUPPORTED: (
        {"organize", "organise", "rename", "compress", "zip", "sort", "gochao", "guchiye"},
        ("গুছ", "গোছ"),
        (),
    ),
}

SEARCH_CUES = {
    "find", "search", "show", "list", "about", "mentioning", "mention",
    "khuje", "khujo", "khojo", "khujun", "niye", "shomporke", "somporke",
}
SEARCH_CUE_PREFIXES = ("খুঁজ", "খুজ", "খোঁজ", "দেখা", "নিয়ে", "সম্পর্ক")

LOCATE_CUES = {"where", "kothay", "kothai", "locate", "path", "location", "located"}
LOCATE_CUE_PREFIXES = ("কোথা",)

INFO_QUESTION = {
    "how", "what", "why", "when", "which", "who", "kivabe", "kibhabe", "keno",
    "kokhon", "kobe", "কীভাবে", "কিভাবে", "কেন", "কখন",
}
MODAL_QUESTION = {"can", "could", "would", "should", "is", "are", "does", "do", "will"}
NEGATION = {"not", "dont", "never", "na", "naa", "nai", "না", "নয়", "নাই"}

FILLER = {
    "the", "a", "an", "my", "please", "file", "files", "now", "it", "this", "that",
    "to", "into", "in", "of", "make", "send", "from", "and", "recycle", "bin",
    "koro", "kore", "dao", "din", "den", "ta", "ti", "er", "e", "te", "pathao", "banao",
    "করো", "করুন", "দাও", "দিন", "এর", "টা", "টি", "ফাইল", "ফাইলটা", "আমার", "নাও", "বানাও", "এ",
}

_PUNCT = " \t.,;:!?()[]\"'“”"
_FILE_EXT = r"\.(pdf|txt|md|docx?|xlsx?|pptx?|csv|png|jpe?g|zip|py|json)$"


@dataclass
class Command:
    intent: str
    target: str = ""
    destination: str = ""
    reason: str = ""


def _looks_like_file(token: str) -> bool:
    if re.search(_FILE_EXT, token, re.I):
        return True
    return bool(
        re.fullmatch(r"[A-Za-z0-9_\-.]+", token)
        and re.search(r"[A-Za-z]", token)
        and re.search(r"\d", token)
    )


def _find_verbs(tokens: list[str]) -> set[str]:
    joined = " " + " ".join(tokens) + " "
    token_set = set(tokens)
    found = set()
    for intent, (exact, prefixes, phrases) in VERBS.items():
        if (
            token_set & exact
            or any(t.startswith(p) for t in tokens for p in prefixes)
            or any(ph in joined for ph in phrases)
        ):
            found.add(intent)
    return found


def _is_verb_token(token: str) -> bool:
    for exact, prefixes, _ in VERBS.values():
        if token in exact or any(token.startswith(p) for p in prefixes):
            return True
    return False


def _split_destination(text: str) -> tuple[str, str]:
    """Separate 'where to' from the rest. Handles 'to X', 'X-e/X-এ' and 'X e move'."""
    m = re.search(r"\b(?:to|into)\s+(.+?)\s*$", text, re.I)
    if m:
        dest = re.sub(r"^(the\s+)?(folder\s+)?", "", m.group(1), flags=re.I)
        return text[: m.start()], dest.strip(_PUNCT)
    m = re.search(r"(\S+?)(?:-এ|-e|-te)(?=\s|$)", text)
    if m:
        return text[: m.start()] + text[m.end():], m.group(1)
    m = re.search(r"(\S+)\s+e\s+(?=(?:move|mov|copy|soriye|sorao|shorao))", text, re.I)
    if m:
        return text[: m.start()] + text[m.end():], m.group(1)
    return text, ""


def _extract_target(text: str) -> str:
    for raw in text.split():
        token = raw.strip(_PUNCT)
        if _looks_like_file(token):
            return token
    quoted = re.search(r'["“]([^"”]+)["”]', text)
    if quoted:
        return quoted.group(1).strip()
    rest = [t for t in _tokenize(text.lower()) if t not in FILLER and not _is_verb_token(t)]
    return " ".join(rest)


def classify(text: str) -> Command:
    """Rule-based intent detection. Errors are biased away from DELETE on purpose."""
    text = unicodedata.normalize("NFC", text or "").strip()
    low = text.lower()
    tokens = _tokenize(low)
    if not tokens:
        return Command(UNKNOWN, reason="empty")

    verbs = _find_verbs(tokens)
    search_cue = bool(set(tokens) & SEARCH_CUES) or any(
        t.startswith(SEARCH_CUE_PREFIXES) for t in tokens
    )
    info_question = tokens[0] in INFO_QUESTION
    modal_question = tokens[0] in MODAL_QUESTION or low.endswith("?")
    negated = bool(set(tokens) & NEGATION) or "don't" in low or "do not" in low

    if verbs:
        # a question about an action, or a search that mentions an action word, is a search
        if info_question or search_cue:
            return Command(SEARCH, text, reason="action word inside a question or search")
        if negated:
            return Command(UNKNOWN, reason="negated")
        if modal_question:
            return Command(UNKNOWN, reason="question form, ask the user to confirm")
        if len(verbs) > 1 or UNSUPPORTED in verbs:
            return Command(UNKNOWN, reason="ambiguous or unsupported action")

        intent = next(iter(verbs))
        head, destination = (text, "")
        if intent in (MOVE, COPY):
            head, destination = _split_destination(text)
        target = _extract_target(head)
        if not target:
            return Command(UNKNOWN, reason="no target")
        return Command(intent, target, destination)

    if set(tokens) & LOCATE_CUES or any(t.startswith(LOCATE_CUE_PREFIXES) for t in tokens):
        for raw in text.split():
            token = raw.strip(_PUNCT)
            if _looks_like_file(token):
                return Command(LOCATE, token)

    return Command(SEARCH, text)
