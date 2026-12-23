import unittest
from retries import simulate


class Ordinary(unittest.TestCase):
    def test_growth_and_cap(self):
        x = simulate({"jobs": {"t": [2, 3, 3]}, "until": 12, "actions": [
            [1, "fail", "t", 1], [4, "fail", "t", 2], [8, "fail", "t", 3]]})
        self.assertEqual(x["starts"], [[0, "t", 1, 0], [3, "t", 2, 3], [7, "t", 3, 7]])
        self.assertEqual(x["state"]["t"], ["exhausted", 3, None])

    def test_terminal(self):
        x = simulate({"jobs": {"t": [1, 1, 2]}, "until": 10, "actions": [
            [1, "succeed", "t", 1], [1, "fail", "t", 1], [2, "cancel", "t"]]})
        self.assertEqual(x["state"], {"t": ["succeeded", 1, None]})
