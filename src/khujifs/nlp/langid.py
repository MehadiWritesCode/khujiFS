import math
import re
from collections import Counter

from khujifs.nlp.translit import expand_query, to_bangla

TRAIN_LABELS = ("english", "banglish")  # mixed files are excluded from training


def _ngrams(text: str, sizes=(2, 3)) -> list[str]:
    letters = re.sub(r"[^a-z]+", " ", text.lower()).strip()
    padded = f" {letters} "
    grams = []
    for n in sizes:
        grams.extend(padded[i:i + n] for i in range(len(padded) - n + 1))
    return grams


class LatinLangDetector:
    """Character n-gram Naive Bayes that separates English from romanized Bangla."""

    def __init__(self):
        self.counts: dict[str, Counter] = {}
        self.totals: dict[str, int] = {}
        self.vocab: set[str] = set()

    def fit(self, samples: dict[str, list[str]]) -> "LatinLangDetector":
        for label, texts in samples.items():
            counter = Counter()
            for text in texts:
                counter.update(_ngrams(text))
            self.counts[label] = counter
            self.totals[label] = sum(counter.values())
            self.vocab.update(counter)
        return self

    def predict(self, text: str) -> str:
        grams = _ngrams(text)
        size = max(len(self.vocab), 1)
        best_label, best_score = "english", -math.inf
        for label, counter in self.counts.items():
            # equal priors on purpose: the corpus has far more English text
            score = sum(
                math.log((counter[g] + 1) / (self.totals[label] + size)) for g in grams
            )
            if score > best_score:
                best_label, best_score = label, score
        return best_label


def detect_language(text: str, detector: LatinLangDetector) -> str:
    """Return 'bangla' (Bangla script), 'other' (no letters) or the detector label."""
    bangla = sum(1 for ch in text if "\u0980" <= ch <= "\u09ff")
    latin = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    if bangla and bangla >= latin:
        return "bangla"
    if latin == 0:
        return "other"
    return detector.predict(text)


def training_samples(conn, file_language: dict[str, str]) -> dict[str, list[str]]:
    samples: dict[str, list[str]] = {label: [] for label in TRAIN_LABELS}
    rows = conn.execute(
        "SELECT f.name, c.text FROM chunks c JOIN files f ON f.file_id = c.file_id "
        "WHERE f.status = 'active'"
    ).fetchall()
    for row in rows:
        label = file_language.get(row["name"])
        if label in samples:
            samples[label].append(row["text"])
    return samples


def build_detector(conn, file_language: dict[str, str]) -> LatinLangDetector:
    return LatinLangDetector().fit(training_samples(conn, file_language))


def make_auto_transform(detector: LatinLangDetector, mode: str = "replace"):
    """Transliterate a query only when it is detected as Banglish."""
    convert = to_bangla if mode == "replace" else expand_query

    def transform(query: str) -> str:
        return convert(query) if detect_language(query, detector) == "banglish" else query

    return transform
