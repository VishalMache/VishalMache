from datetime import date
import unittest
from activity import streaks, render, DAY


class TestStreaks(unittest.TestCase):
    today = date(2026, 1, 2)

    def history(self, counts):
        return {self.today - n * DAY: value for n, value in enumerate(reversed(counts))}

    def test_year_change_and_open_day(self):
        current, best = streaks(self.history([1, 3, 1, 0]), self.today)
        self.assertEqual(current, (3, self.today - DAY))
        self.assertEqual(current, best)

    def test_break_and_restart(self):
        self.assertEqual(streaks(self.history([1, 1, 1, 0, 2]), self.today),
                         ((1, self.today), (3, self.today - 2 * DAY)))

    def test_broken_streak(self):
        self.assertEqual(streaks(self.history([4, 0, 0]), self.today)[0], (0, None))

    def test_no_activity(self):
        self.assertEqual(streaks({}, self.today), ((0, None), (0, None)))

    def test_render(self):
        svg = render(self.history([1, 1, 0, 2]), self.today, 17)
        self.assertIn('3 active days out of 365', svg)
        self.assertIn('1</tspan> day</text>', svg)
        self.assertIn('17 public repositories', svg)
        self.assertEqual(svg.count('width="16" height="16"'), 365)


if __name__ == '__main__':
    unittest.main()
