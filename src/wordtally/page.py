"""Writing a page of a text's numbers."""

import argparse
import sys
from html import escape
from pathlib import Path

from wordtally.readability import reading_ease
from wordtally.sentences import count_sentences
from wordtally.tally import most_common, tally, words
from wordtally.text import TextError, read_text

_STYLE = """
:root {
  --ground: #f6f3ec;
  --paper: #fffdf8;
  --ink: #222;
  --quiet: #5a5650;
  --rule: #ddd6c6;
}
body {
  margin: 0;
  padding: 2rem 1rem;
  background: var(--ground);
  color: var(--ink);
  font-family: Georgia, serif;
}
main {
  max-width: 34rem;
  margin: 0 auto;
  padding: 2rem;
  background: var(--paper);
  border: 1px solid var(--rule);
}
h1 {
  font-weight: normal;
  font-size: 1.6rem;
  margin: 0 0 1.5rem;
  overflow-wrap: anywhere;
}
.numbers {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(7rem, 1fr));
  gap: 1rem;
  margin: 0 0 2rem;
}
.numbers div { display: flex; flex-direction: column-reverse; justify-content: flex-end; }
.numbers dd { margin: 0; font-size: 2rem; overflow-wrap: anywhere; }
.numbers dt, h2 {
  font-size: 0.75rem;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--quiet);
}
h2 { font-weight: normal; }
p { color: var(--quiet); }
.common { display: grid; grid-template-columns: 1fr auto; margin: 0; }
.common dt, .common dd { margin: 0; padding: 0.25rem 0; border-bottom: 1px solid var(--rule); }
.common dt { min-width: 0; overflow-wrap: anywhere; }
.common dd { text-align: right; padding-left: 1rem; }
@media (max-width: 30rem) { main { padding: 1.25rem; } }
@media print { body { background: #fff; padding: 0; } main { border: 0; } }
"""


def _numbers(text: str) -> list[tuple[str, str]]:
    """The four numbers of a text, each as a (label, value) pair."""
    ease = reading_ease(text)
    found = words(text)
    return [
        ("words", str(len(found))),
        ("distinct words", str(len(set(found)))),
        ("sentences", str(count_sentences(text))),
        ("reading ease", "n/a" if ease is None else str(ease)),
    ]


def render(name: str, text: str) -> str:
    """The HTML page for a text called `name`."""
    figures = "".join(
        f"<div><dt>{label}</dt><dd>{escape(value)}</dd></div>" for label, value in _numbers(text)
    )
    ranked = most_common(tally(text), 10)
    if ranked:
        common = "".join(f"<dt>{escape(word)}</dt><dd>{count}</dd>" for word, count in ranked)
        listing = f'<h2>Most common words</h2>\n<dl class="common">{common}</dl>'
    else:
        listing = "<p>No words.</p>"
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{escape(name)}</title>\n<style>{_STYLE}</style>\n</head>\n<body>\n<main>\n"
        f'<h1>{escape(name)}</h1>\n<dl class="numbers">{figures}</dl>\n'
        f"{listing}\n</main>\n</body>\n</html>\n"
    )


def main(argv: list[str] | None = None) -> int:
    """Write an HTML page of a text file's numbers."""
    parser = argparse.ArgumentParser(prog="python -m wordtally.page", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    parser.add_argument("out", type=Path, help="The HTML file to write.")
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"page: {err}", file=sys.stderr)
        return 1
    args.out.write_text(render(args.path.name, text), encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
