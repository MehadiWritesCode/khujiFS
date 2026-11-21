def language_family(language: str) -> str:
    """Map a language label to its family: banglish, banglish-mixed and
    banglish_variant all count as 'banglish'."""
    return "banglish" if language.startswith("banglish") else language


def split_relevant(
    query_language: str, relevant: set[str], file_language: dict[str, str]
) -> tuple[set[str], set[str]]:
    """Split relevant files into (same-language, cross-language) sets."""
    family = language_family(query_language)
    same = {f for f in relevant if language_family(file_language.get(f, "")) == family}
    return same, relevant - same
