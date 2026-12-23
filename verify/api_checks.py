import copy
import unittest

from retries import simulate


class RecoveryContract(unittest.TestCase):
    def test_unchanged(self):
        d = {"jobs": {"job": [3, 4, 3]}, "actions": [
            [1, "fail", "job", 1], [2, "pause", "x"], [3, "reload"],
            [4, "resume", "x"]], "until": 10}
        before = copy.deepcopy(d)
        x = simulate(d)
        self.assertEqual(before, d)
        x["starts"].clear()
        self.assertEqual(simulate(d)["starts"], [[0, "job", 1, 0], [4, "job", 2, 4]])

    def test_multiple_restarts(self):
        d = {"jobs": {"k": [2, 4, 3]}, "actions": [
            [1, "fail", "k", 1], [2, "reload"], [2, "reload"]], "until": 3}
        self.assertEqual(simulate(d)["starts"][1:], [[3, "k", 2, 3]])
