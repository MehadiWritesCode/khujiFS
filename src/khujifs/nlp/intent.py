import re
import unicodedata
from dataclasses import dataclass, field

from khujifs.policy.names import ALLOWED_FILE_EXTENSIONS, file_extension
from khujifs.retrieval.keyword import _tokenize

SEARCH, LOCATE, DELETE, MOVE, COPY, CREATE, UNKNOWN = (
    "SEARCH", "LOCATE", "DELETE", "MOVE", "COPY", "CREATE", "UNKNOWN",
)
UNSUPPORTED = "UNSUPPORTED"  # recognised verb with no implementation yet


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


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
    CREATE: (
        {"create", "mkdir", "toiri", "toiree"},
        (_nfc("তৈর"),),
        (),
    ),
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

# words that mean "go and search" (the command is a search) vs words that only name a topic
SEARCH_VERB_CUES = {"find", "search", "show", "list", "khuje", "khujo", "khojo", "khujun"}
SEARCH_VERB_PREFIXES = tuple(_nfc(p) for p in ("খুঁজ", "খুজ", "খোঁজ", "দেখা"))
TOPIC_CUES = {_nfc(w) for w in ("about", "mentioning", "mention", "niye", "shomporke",
                                "somporke", "নিয়ে")}
TOPIC_PREFIXES = tuple(_nfc(p) for p in ("নিয়ে", "সম্পর্ক"))
TOPIC_STOP = {_nfc(w) for w in (
    "that", "which", "who", "has", "have", "had", "contain", "contains", "containing", "with",
    "all", "any", "every", "each", "those", "these", "some", "je", "jei", "jeta", "ota", "seta",
    "sheta", "ache", "achhe", "ei", "oi", "koi", "যে", "যেটা", "যেগুলো", "আছে", "সেটা",
    "সেগুলো", "ওটা", "এটা", "সব", "সবগুলো", "যার", "যেখানে", "থাকে", "কই",
)}
TAIL_EXTRA = {_nfc(w) for w in ("ফেলো", "ফেলুন", "ফেল", "fele", "felo", "felun")}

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

# create commands
WEAK_CREATE = {"make", "banao", "banai"}
WEAK_CREATE_PREFIXES = (_nfc("বানা"),)
FOLDER_NOUNS = {_nfc(w) for w in (
    "folder", "folders", "directory", "directories", "dir", "subfolder", "subfolders",
    "ফোল্ডার", "ডিরেক্টরি")}
FILE_NOUNS = {_nfc(w) for w in ("file", "files", "ফাইল", "ফাইলটা")}
CREATE_STOP = {_nfc(w) for w in (
    "and", "ar", "o", "এবং", "ও", "আর", "named", "called", "name", "new", "notun", "নতুন",
    "just", "only", "shudhu", "শুধু", "also", "then", "with", "one", "ekta", "একটা", "at",
    "here", "ekhane", "এখানে", "inside", "within", "under")}

_PUNCT = " \t.,;:!?()[]\"'“”"
_NAME_PUNCT = " \t;:!?()[]\"'“”"
_FILE_EXT = r"\.(pdf|txt|md|docx?|xlsx?|pptx?|csv|png|jpe?g|zip|py|json)$"


@dataclass
class Command:
    intent: str
    target: str = ""
    destination: str = ""
    reason: str = ""
    by_content: bool = False  # the target is a topic, not a file name
    items: list = field(default_factory=list)  # CREATE: (kind, relative path) pairs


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


def _has_prefix(token: str, prefixes) -> bool:
    return any(token.startswith(p) for p in prefixes)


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


def _content_action(text, tokens, verbs, negated, modal_question):
    """'delete the files about X': the target is a topic. Returns a Command, or None
    when the sentence is better treated as a plain search. The caller never executes
    this: the chat shows a pick-list of guesses first."""
    if negated or modal_question or len(verbs) != 1:
        return None
    intent = next(iter(verbs))
    if intent not in (DELETE, MOVE, COPY):
        return None
    if set(tokens) & SEARCH_VERB_CUES or any(_has_prefix(t, SEARCH_VERB_PREFIXES) for t in tokens):
        return None  # "find files about ..." is a search
    if not (set(tokens) & TOPIC_CUES or any(_has_prefix(t, TOPIC_PREFIXES) for t in tokens)):
        return None
    meaningful = [t for t in tokens if t not in FILLER and t not in TAIL_EXTRA]
    if not meaningful or not (_is_verb_token(meaningful[0]) or _is_verb_token(meaningful[-1])):
        return None  # the action word must start or end the command
    head, destination = (text, "")
    if intent in (MOVE, COPY):
        head, destination = _split_destination(text)
    topic = " ".join(
        t for t in _tokenize(head.lower())
        if t not in FILLER and t not in TOPIC_STOP and t not in TAIL_EXTRA
        and t not in TOPIC_CUES and not _has_prefix(t, TOPIC_PREFIXES)
        and not _is_verb_token(t)
    )
    if not topic:
        return None
    return Command(intent, topic, destination, by_content=True)


def _weak_create(text: str, tokens: list[str]) -> bool:
    """'make folder x' or 'abc.txt banao': a weak verb counts only with a folder word
    or a file name that has an allowed extension."""
    if not any(t in WEAK_CREATE or _has_prefix(t, WEAK_CREATE_PREFIXES) for t in tokens):
        return False
    if any(t in FOLDER_NOUNS for t in tokens):
        return True
    words = [w.strip(_NAME_PUNCT).rstrip(".") for w in text.replace(",", " ").split()]
    return any("." in w and file_extension(w) in ALLOWED_FILE_EXTENSIONS for w in words)


def _clean_name(token: str) -> str:
    return token.strip(_NAME_PUNCT).rstrip(".")


def _parse_create(text: str):
    """Read 'create folder mylab and create subfolders abc.txt 1.txt' into
    ([(kind, relative path), ...], parent). Names are only parsed here; the real
    safety checks are in khujifs.ops.create."""
    working = text.replace(",", " ")
    parent = ""
    m = re.search(
        r"\b(?:in|inside|within|under)\s+(?:the\s+)?(?:folder\s+)?(\S+?)(?:\s+(?:folder|directory))?\s*$",
        working, re.I)
    if m:
        parent = _clean_name(m.group(1))
        working = working[: m.start()]
    else:
        m = re.search(r"(\S+?)(?:-এ|-e|-te)(?=\s|$)", working)
        if m:
            parent = _clean_name(m.group(1))
            working = working[: m.start()] + working[m.end():]

    tokens = [t for t in (_clean_name(w) for w in working.split()) if t]
    consumed: set[int] = set()
    stop = FILLER | CREATE_STOP

    def is_name(i: int) -> bool:
        low = tokens[i].lower()
        return (i not in consumed and low not in stop and low not in FOLDER_NOUNS
                and low not in FILE_NOUNS and low not in WEAK_CREATE
                and not _has_prefix(low, WEAK_CREATE_PREFIXES) and not _is_verb_token(low))

    items, bare = [], []
    i = 0
    while i < len(tokens):
        low = tokens[i].lower()
        if i in consumed:
            i += 1
        elif low in FOLDER_NOUNS or low in FILE_NOUNS:
            kind = "folder" if low in FOLDER_NOUNS else "file"
            names, k = [], i + 1
            while k < len(tokens) and is_name(k) and "." not in tokens[k]:
                names.append(k)
                k += 1
            if names:
                i = k
            else:  # the name may come first: "mylab folder"
                j = i - 1
                while j >= 0 and tokens[j].lower() in stop:
                    j -= 1
                if j >= 0 and is_name(j) and "." not in tokens[j]:
                    names = [j]
                i += 1
            for n in names:
                consumed.add(n)
                items.append((kind, tokens[n]))
        elif "." in tokens[i] and is_name(i):
            consumed.add(i)
            items.append(("file", tokens[i]))
            i += 1
        else:
            if is_name(i):
                bare.append(tokens[i])
            i += 1

    if not items and bare:
        items = [("file", b) for b in bare]
    items = [(k, n if k == "folder" or "." in n else n + ".txt") for k, n in items]

    folders = [n for k, n in items if k == "folder"]
    if parent and len(folders) == 1 and parent.lower() == folders[0].lower():
        parent = ""  # "... inside mylab" where mylab is created in the same command
    nest_in = folders[0] if len(folders) == 1 and not parent else None
    out = []
    for kind, name in items:
        if kind == "file" and nest_in:
            out.append((kind, f"{nest_in}/{name}"))
        else:
            out.append((kind, name))
    return out, parent


def classify(text: str) -> Command:
    """Rule-based intent detection. Errors are biased away from DELETE on purpose."""
    text = unicodedata.normalize("NFC", text or "").strip()
    low = text.lower()
    tokens = _tokenize(low)
    if not tokens:
        return Command(UNKNOWN, reason="empty")

    verbs = _find_verbs(tokens)
    if not verbs and _weak_create(text, tokens):
        verbs = {CREATE}
    search_cue = bool(set(tokens) & SEARCH_CUES) or any(
        t.startswith(SEARCH_CUE_PREFIXES) for t in tokens
    )
    info_question = tokens[0] in INFO_QUESTION
    modal_question = tokens[0] in MODAL_QUESTION or low.endswith("?")
    negated = bool(set(tokens) & NEGATION) or "don't" in low or "do not" in low

    if verbs:
        if info_question:
            return Command(SEARCH, text, reason="action word inside a question")
        if search_cue:
            action = _content_action(text, tokens, verbs, negated, modal_question)
            return action or Command(SEARCH, text, reason="action word inside a search")
        if negated:
            return Command(UNKNOWN, reason="negated")
        if modal_question:
            return Command(UNKNOWN, reason="question form, ask the user to confirm")
        if len(verbs) > 1 or UNSUPPORTED in verbs:
            return Command(UNKNOWN, reason="ambiguous or unsupported action")

        intent = next(iter(verbs))
        if intent == CREATE:
            items, parent = _parse_create(text)
            if not items:
                return Command(UNKNOWN, reason="nothing to create")
            return Command(CREATE, destination=parent, items=items)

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
