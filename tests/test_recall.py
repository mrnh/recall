import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from recall.deck import AGAIN, EASY, GOOD, HARD, Card, Deck, schedule


class TestSchedule(unittest.TestCase):
    def test_first_good_review_sets_one_day_interval(self):
        card = Card(front="q", back="a")
        today = date(2026, 1, 1)
        schedule(card, GOOD, today)
        self.assertEqual(card.interval, 1)
        self.assertEqual(card.repetitions, 1)
        self.assertEqual(card.due, "2026-01-02")

    def test_second_good_review_sets_six_day_interval(self):
        card = Card(front="q", back="a")
        today = date(2026, 1, 1)
        schedule(card, GOOD, today)
        schedule(card, GOOD, date(2026, 1, 2))
        self.assertEqual(card.interval, 6)
        self.assertEqual(card.repetitions, 2)

    def test_third_good_review_multiplies_interval_by_ease(self):
        card = Card(front="q", back="a")
        schedule(card, GOOD, date(2026, 1, 1))  # interval 1, ease unchanged at 2.5
        schedule(card, GOOD, date(2026, 1, 2))  # interval 6
        schedule(card, GOOD, date(2026, 1, 8))  # interval round(6 * 2.5) = 15
        self.assertEqual(card.interval, 15)
        self.assertEqual(card.repetitions, 3)

    def test_good_grade_leaves_ease_unchanged(self):
        card = Card(front="q", back="a")
        schedule(card, GOOD, date(2026, 1, 1))
        self.assertAlmostEqual(card.ease, 2.5)

    def test_easy_grade_raises_ease(self):
        card = Card(front="q", back="a")
        schedule(card, EASY, date(2026, 1, 1))
        self.assertAlmostEqual(card.ease, 2.6)

    def test_hard_grade_lowers_ease(self):
        card = Card(front="q", back="a")
        schedule(card, HARD, date(2026, 1, 1))
        self.assertAlmostEqual(card.ease, 2.36)

    def test_lapse_resets_repetitions_and_interval(self):
        card = Card(front="q", back="a")
        schedule(card, GOOD, date(2026, 1, 1))
        schedule(card, GOOD, date(2026, 1, 2))
        schedule(card, GOOD, date(2026, 1, 8))  # deep into repetitions now
        self.assertGreater(card.repetitions, 0)
        schedule(card, AGAIN, date(2026, 1, 23))
        self.assertEqual(card.repetitions, 0)
        self.assertEqual(card.interval, 1)
        self.assertEqual(card.due, "2026-01-24")

    def test_ease_never_drops_below_floor(self):
        card = Card(front="q", back="a")
        today = date(2026, 1, 1)
        for _ in range(20):
            schedule(card, AGAIN, today)
        self.assertGreaterEqual(card.ease, 1.3)

    def test_last_reviewed_is_stamped(self):
        card = Card(front="q", back="a")
        self.assertIsNone(card.last_reviewed)
        schedule(card, GOOD, date(2026, 1, 1))
        self.assertEqual(card.last_reviewed, "2026-01-01")


class TestCardDueness(unittest.TestCase):
    def test_freshly_added_card_is_due_today(self):
        card = Card(front="q", back="a")
        self.assertTrue(card.is_due(date.today()))

    def test_card_scheduled_in_the_future_is_not_due(self):
        card = Card(front="q", back="a")
        schedule(card, GOOD, date(2026, 1, 1))  # due 2026-01-02
        self.assertFalse(card.is_due(date(2026, 1, 1)))
        self.assertTrue(card.is_due(date(2026, 1, 2)))


class TestCardSerialization(unittest.TestCase):
    def test_json_round_trip_preserves_all_fields(self):
        card = Card(front="capital of France?", back="Paris")
        schedule(card, GOOD, date(2026, 1, 1))
        restored = Card.from_json(card.to_json())
        self.assertEqual(restored, card)


class TestDeck(unittest.TestCase):
    def test_load_missing_file_returns_empty_deck(self):
        deck = Deck.load(Path("/nonexistent/does-not-exist.jsonl"))
        self.assertEqual(deck.cards, [])

    def test_save_then_load_round_trips_cards(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cards.jsonl"
            deck = Deck()
            deck.add("q1", "a1")
            deck.add("q2", "a2")
            deck.save(path)

            reloaded = Deck.load(path)
            self.assertEqual(len(reloaded.cards), 2)
            self.assertEqual(reloaded.cards[0].front, "q1")
            self.assertEqual(reloaded.cards[1].back, "a2")

    def test_due_filters_by_date(self):
        deck = Deck()
        soon = deck.add("due soon", "a")
        later = deck.add("due later", "a")
        schedule(later, GOOD, date(2026, 1, 1))  # pushes it to 2026-01-02
        soon.due = "2026-01-01"

        due_today = deck.due(date(2026, 1, 1))
        self.assertIn(soon, due_today)
        self.assertNotIn(later, due_today)

    def test_find_by_id(self):
        deck = Deck()
        card = deck.add("q", "a")
        self.assertIs(deck.find(card.id), card)
        self.assertIsNone(deck.find("no-such-id"))


if __name__ == "__main__":
    unittest.main()
