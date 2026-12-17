"""Counting the paragraphs in a text."""

import re


def count_paragraphs(text: str) -> int:
    """How many paragraphs `text` holds.

    Paragraphs are separated by one or more blank lines (lines holding only whitespace).
    """
    return sum(1 for block in re.split(r"\n\s*\n", text) if block.strip())
