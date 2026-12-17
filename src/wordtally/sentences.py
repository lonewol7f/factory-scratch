"""Counting the sentences in a text."""

import re

from wordtally.tally import words

SENTENCE_END = re.compile(r"[.!?](?=\s|\Z)")


def count_sentences(text: str) -> int:
    """How many sentences `text` holds.

    A sentence ends at `.`, `!` or `?` followed by whitespace or the end of the text.
    Words after the last such mark count as one more sentence. Abbreviations are not
    handled, so "Dr." ends a sentence.
    """
    ends = list(SENTENCE_END.finditer(text))
    rest = text[ends[-1].end() :] if ends else text
    return len(ends) + (1 if words(rest) else 0)
