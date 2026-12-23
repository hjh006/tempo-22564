import copy
import unittest

from retries import simulate


class Recovery(unittest.TestCase):
    def run_doc(self, actions, end=25, jobs=None):
        doc = {"jobs": jobs or {"build": [5, 9, 3]}, "until": end, "actions": actions}
        before = copy.deepcopy(doc)
        output = simulate(doc)
        self.assertEqual(doc, before)
        self.assertEqual(simulate(doc), output)
        return output

    def test_overlap_and_restart(self):
        actions = [[2, "fail", "build", 1], [3, "pause", "p"], [4, "pause", "q"],
                   [6, "reload"], [7, "resume", "q"], [8, "reload"],
                   [10, "resume", "p"], [10, "resume", "p"]]
        out = self.run_doc(actions)
        self.assertEqual(out["starts"], [[0, "build", 1, 0], [10, "build", 2, 7]])
        self.assertEqual(out["state"]["build"], ["running", 2, None])

    def test_resume_before_due_and_same_tick_cancel(self):
        actions = [[2, "fail", "build", 1], [3, "pause", "p"], [6, "resume", "p"]]
        self.assertEqual(self.run_doc(actions)["starts"][1:], [[7, "build", 2, 7]])
        out = self.run_doc(actions + [[7, "cancel", "build"]])
        self.assertEqual(out["starts"], [[0, "build", 1, 0]])
        self.assertEqual(out["state"]["build"], ["cancelled", 1, None])

    def test_failure_under_pause_cap_and_limit(self):
        out = self.run_doc([[1, "pause", "p"], [2, "fail", "build", 1],
                            [9, "resume", "p"], [10, "fail", "build", 2],
                            [18, "reload"], [21, "fail", "build", 3]])
        self.assertEqual(out["starts"][-1], [19, "build", 3, 19])
        self.assertEqual(out["state"]["build"], ["exhausted", 3, None])
        self.assertEqual(len(out["starts"]), 3)

    def test_deadline_precedes_lexical_order(self):
        jobs = {"a": [4, 5, 2], "b": [2, 6, 2]}
        out = self.run_doc([[1, "pause", "x"], [1, "fail", "a", 1],
                            [2, "fail", "b", 1], [8, "resume", "x"]], jobs=jobs)
        self.assertEqual(out["starts"][2:], [[8, "b", 2, 4], [8, "a", 2, 5]])

    def test_growth_before_saturation(self):
        events = [[t, "fail", "q", i] for i, t in enumerate([0, 2, 5, 10], 1)]
        out = self.run_doc(events, end=18, jobs={"q": [1, 24, 5]})
        self.assertEqual([row[-1] for row in out["failures"]], [1, 4, 9, 18])
        self.assertEqual(out["starts"][-1], [18, "q", 5, 18])
