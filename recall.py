#!/usr/bin/env python3
"""recall — a plain-text, git-friendly spaced repetition CLI.

Cards live in a JSON-Lines file (default: cards.jsonl) so the whole
deck stays greppable, diffable, and editable by hand instead of locked
in an app's database. Scheduling follows the classic SM-2 algorithm
(see recall/deck.py).
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from recall.deck import GRADE_NAMES, Deck, schedule


def cmd_add(args: argparse.Namespace) -> None:
    deck = Deck.load(args.file)
    card = deck.add(args.front, args.back)
    deck.save(args.file)
    print(f"added {card.id}: {card.front!r} -> {card.back!r}")


def cmd_review(args: argparse.Namespace) -> None:
    deck = Deck.load(args.file)
    due = deck.due()
    if not due:
        print("nothing due — come back later.")
        return
    print(f"{len(due)} card(s) due.\n")
    for card in due:
        print(f"  {card.front}")
        input("  (press enter to reveal) ")
        print(f"  {card.back}")
        grade = None
        while grade is None:
            answer = input("  again / hard / good / easy > ").strip().lower()
            grade = GRADE_NAMES.get(answer)
            if grade is None:
                print("  please answer: again, hard, good, or easy")
        schedule(card, grade)
        print(f"  -> next review in {card.interval} day(s)\n")
    deck.save(args.file)


def cmd_list(args: argparse.Namespace) -> None:
    deck = Deck.load(args.file)
    if not deck.cards:
        print("deck is empty.")
        return
    for card in sorted(deck.cards, key=lambda c: c.due):
        flag = "DUE" if card.is_due() else "   "
        print(f"[{flag}] {card.id}  due {card.due}  {card.front!r}")


def cmd_stats(args: argparse.Namespace) -> None:
    deck = Deck.load(args.file)
    today = date.today()
    due = len(deck.due(today))
    print(f"{len(deck.cards)} card(s) total, {due} due today ({today.isoformat()}).")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="recall", description=__doc__)
    parser.add_argument(
        "--file",
        type=Path,
        default=Path("cards.jsonl"),
        help="deck file to use (default: cards.jsonl)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="add a new card")
    p_add.add_argument("front", help="the prompt side")
    p_add.add_argument("back", help="the answer side")
    p_add.set_defaults(func=cmd_add)

    p_review = sub.add_parser("review", help="review all due cards")
    p_review.set_defaults(func=cmd_review)

    p_list = sub.add_parser("list", help="list every card in the deck")
    p_list.set_defaults(func=cmd_list)

    p_stats = sub.add_parser("stats", help="show deck size and due count")
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
