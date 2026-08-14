# recall

A plain-text, git-friendly spaced repetition CLI.

Most spaced-repetition tools (Anki and friends) ask you to trust their
storage: an app, a database, a sync account. `recall` doesn't. Your
whole deck is a [JSON Lines](https://jsonlines.org/) file — one
flashcard per line, human-readable, `grep`-able, diffable, and trivial
to keep in a git repo next to whatever notes it's testing you on. If
the tool disappears tomorrow, your cards are still just... a text file.

Reviews are scheduled with **SM-2**, the algorithm behind early Anki:
grade a card `again` / `hard` / `good` / `easy` and it computes the
next interval and adjusts an ease factor accordingly.

No dependencies beyond the Python 3 standard library.

## Usage

```sh
python3 recall.py add "capital of France?" "Paris"
python3 recall.py review     # walks every due card, prompts for a grade
python3 recall.py list       # show every card and its next due date
python3 recall.py stats      # deck size + how many are due today
```

Deck defaults to `cards.jsonl` in the current directory; point at a
different file (or a different deck entirely) with `--file`:

```sh
python3 recall.py --file ~/notes/spanish.jsonl add "gato" "cat"
```

Because it's just JSON Lines, you can also read, edit, filter, or
merge decks with ordinary text tools:

```sh
grep -c '"repetitions": 0' cards.jsonl   # cards never reviewed yet
jq -r .front cards.jsonl                  # list every prompt
```

## Interface

Terminal only — no GUI. The CLI is `argparse` + plain `print()`/
`input()` (no ANSI escapes, no curses), so it runs anywhere Python 3's
standard library runs: Linux, macOS, Windows (cmd, PowerShell, or
WSL), or over a bare SSH session.

## How scheduling works

`recall/deck.py` implements SM-2 as a pure function, `schedule(card,
grade, today)`:

- A **lapse** (`again`, or `hard` scored below the pass threshold)
  resets the repetition streak and drops the card back to a 1-day
  interval.
- A **pass** grows the interval: 1 day → 6 days → `interval × ease`
  from there on, with the ease factor nudged up or down depending on
  how easy the recall felt (floored at 1.3 so a hard card never
  spirals into daily reviews forever).

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
