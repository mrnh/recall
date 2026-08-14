"""Core data model and SM-2 scheduling logic for recall.

A deck is a plain-text, line-oriented file (JSON Lines) of flashcards.
Each line is one card, independently greppable, diffable, and editable
by hand — no database, no binary format, no account. That's the whole
pitch: your memory's backlog should live in a file you own.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

# Grades a reviewer can give when recalling a card, following the
# classic SM-2 quality scale (0-5) collapsed to four buttons, using the
# vocabulary popularized by Anki so the mental model transfers.
AGAIN = 0
HARD = 3
GOOD = 4
EASY = 5

GRADE_NAMES = {"again": AGAIN, "hard": HARD, "good": GOOD, "easy": EASY}

DEFAULT_EASE = 2.5
MIN_EASE = 1.3


@dataclass
class Card:
    front: str
    back: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    ease: float = DEFAULT_EASE
    interval: int = 0  # days until next review, once scheduled at least once
    repetitions: int = 0  # consecutive successful recalls
    due: str = field(default_factory=lambda: date.today().isoformat())
    created: str = field(default_factory=lambda: date.today().isoformat())
    last_reviewed: Optional[str] = None

    def is_due(self, today: Optional[date] = None) -> bool:
        today = today or date.today()
        return date.fromisoformat(self.due) <= today

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, line: str) -> "Card":
        return cls(**json.loads(line))


def schedule(card: Card, grade: int, today: Optional[date] = None) -> Card:
    """Apply one SM-2 review step to `card` in place and return it.

    `grade` is a 0-5 quality score (see AGAIN/HARD/GOOD/EASY above).
    Mirrors SuperMemo's original SM-2 algorithm: a lapse (grade < 3)
    resets the repetition count and drops the card back to a 1-day
    interval; a pass grows the interval (1 -> 6 -> interval*ease) and
    nudges the ease factor up or down depending on how easy the recall
    felt, floored so a card can never spiral into daily reviews forever.
    """
    today = today or date.today()

    if grade < 3:
        card.repetitions = 0
        card.interval = 1
    else:
        if card.repetitions == 0:
            card.interval = 1
        elif card.repetitions == 1:
            card.interval = 6
        else:
            card.interval = round(card.interval * card.ease)
        card.repetitions += 1

    card.ease = max(
        MIN_EASE,
        card.ease + (0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02)),
    )
    card.last_reviewed = today.isoformat()
    card.due = (today + timedelta(days=card.interval)).isoformat()
    return card


class Deck:
    """A collection of cards backed by a JSON-Lines file on disk."""

    def __init__(self, cards: Optional[list[Card]] = None):
        self.cards: list[Card] = cards if cards is not None else []

    @classmethod
    def load(cls, path: Path) -> "Deck":
        if not path.exists():
            return cls()
        with path.open() as f:
            return cls([Card.from_json(line) for line in f if line.strip()])

    def save(self, path: Path) -> None:
        with path.open("w") as f:
            for card in self.cards:
                f.write(card.to_json() + "\n")

    def add(self, front: str, back: str) -> Card:
        card = Card(front=front, back=back)
        self.cards.append(card)
        return card

    def due(self, today: Optional[date] = None) -> list[Card]:
        today = today or date.today()
        return [c for c in self.cards if c.is_due(today)]

    def find(self, card_id: str) -> Optional[Card]:
        for c in self.cards:
            if c.id == card_id:
                return c
        return None
