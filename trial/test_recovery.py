"""Public regressions for the retry timeline and its replay boundary."""
from copy import deepcopy
import unittest

from retries import simulate


class Recovery(unittest.TestCase):
    def test_release_before_at_and_after_due(self):
        for release in (6, 7, 20):
            with self.subTest(release=release):
                doc = {"jobs": {"build": [5, 20, 3]}, "until": 100, "actions": [
                    [2, "fail", "build", 1], [4, "pause", "gate"],
                    [4, "pause", "gate"], [5, "reload"], [5, "reload"],
                    [release, "resume", "gate"], [release, "resume", "gate"],
                    [release, "reload"], [21, "resume", "gate"]]}
                original = deepcopy(doc)
                expected = {
                    "starts": [[0, "build", 1, 0], [max(7, release), "build", 2, 7]],
                    "failures": [[2, "build", 1, 7]],
                    "holds": [], "state": {"build": ["running", 2, None]}}
                self.assertEqual(simulate(doc), expected)
                self.assertEqual(simulate(doc), expected)
                self.assertEqual(doc, original)

    def test_reload_while_waiting_is_transparent(self):
        actions = [[0, "fail", "q", 1], [3, "fail", "q", 2]]
        doc = {"jobs": {"q": [2, 3, 3]}, "until": 6, "actions": actions}
        baseline = simulate(doc)
        self.assertEqual(baseline["starts"], [
            [0, "q", 1, 0], [2, "q", 2, 2], [6, "q", 3, 6]])
        loads = [[1, "reload"], [1, "reload"], [2, "reload"]]
        self.assertEqual(simulate({**doc, "actions": [
            actions[0], *loads, actions[1], [6, "reload"]]}), baseline)

    def test_nested_holds_and_same_tick_repause(self):
        actions = [
            [0, "pause", "w"], [1, "fail", "x", 1], [2, "pause", "a"],
            [2, "reload"], [3, "resume", "w"], [3, "resume", "w"],
            [4, "resume", "a"], [4, "succeed", "x", 2], [4, "pause", "b"],
            [5, "reload"], [5, "pause", "a"], [8, "resume", "b"],
            [9, "resume", "a"], [9, "fail", "x", 2]]
        doc = {"jobs": {"x": [2, 4, 3]}, "actions": actions, "until": 5}
        self.assertEqual(simulate(doc), {
            "starts": [[0, "x", 1, 0]], "failures": [[1, "x", 1, 3]],
            "holds": ["a", "b"], "state": {"x": ["waiting", 1, 3]}})
        self.assertEqual(simulate({**doc, "until": 9}), {
            "starts": [[0, "x", 1, 0], [9, "x", 2, 3]],
            "failures": [[1, "x", 1, 3]], "holds": [],
            "state": {"x": ["running", 2, None]}})

    def test_cancel_beats_due_and_survives_resume(self):
        doc = {"jobs": {"x": [4, 4, 2], "y": [4, 4, 2]}, "until": 30,
               "actions": [[1, "fail", "x", 1], [1, "fail", "y", 1],
                           [5, "cancel", "x"], [5, "pause", "gate"],
                           [7, "resume", "gate"], [7, "cancel", "y"],
                           [8, "reload"], [9, "resume", "gate"]]}
        self.assertEqual(simulate(doc), {
            "starts": [[0, "x", 1, 0], [0, "y", 1, 0]],
            "failures": [[1, "x", 1, 5], [1, "y", 1, 5]],
            "state": {"x": ["cancelled", 1, None], "y": ["cancelled", 1, None]},
            "holds": []})

    def test_backlog_order_and_future_deadline(self):
        jobs = {"z": [1, 1, 2], "b": [3, 3, 2], "a": [3, 3, 2], "c": [9, 9, 2]}
        doc = {"jobs": jobs, "until": 10, "actions": [
            [0, "pause", "x"], [1, "fail", "b", 1], [1, "fail", "a", 1],
            [1, "fail", "c", 1], [2, "fail", "z", 1], [7, "reload"],
            [8, "resume", "x"], [8, "succeed", "b", 2]]}
        result = simulate(doc)
        self.assertEqual(result["starts"], [
            [0, "a", 1, 0], [0, "b", 1, 0], [0, "c", 1, 0], [0, "z", 1, 0],
            [8, "z", 2, 3], [8, "a", 2, 4], [8, "b", 2, 4], [10, "c", 2, 10]])
        self.assertEqual(result["failures"], [
            [1, "b", 1, 4], [1, "a", 1, 4], [1, "c", 1, 10], [2, "z", 1, 3]])
        self.assertEqual(result["state"]["b"], ["running", 2, None])

    def test_stale_reports_exhaustion_and_sparse_clock(self):
        end = 10**12
        doc = {"jobs": {"x": [2, 3, 3]}, "until": end, "actions": [
            [1, "fail", "x", 1], [3, "fail", "x", 2], [4, "fail", "x", 1],
            [4, "fail", "x", 2], [5, "pause", "a"], [end - 2, "reload"],
            [end - 1, "resume", "a"], [end, "pause", "b"],
            [end, "fail", "x", 3], [end, "cancel", "x"], [end, "reload"]]}
        self.assertEqual(simulate(doc), {
            "starts": [[0, "x", 1, 0], [3, "x", 2, 3], [end - 1, "x", 3, 7]],
            "failures": [[1, "x", 1, 3], [4, "x", 2, 7], [end, "x", 3, None]],
            "holds": ["b"], "state": {"x": ["exhausted", 3, None]}})

    def test_pause_at_due_without_reload(self):
        doc = {"jobs": {"job": [5, 9, 2]}, "until": 40, "actions": [
            [2, "fail", "job", 1], [7, "pause", "gate"],
            [10, "resume", "gate"], [11, "succeed", "job", 2]]}
        self.assertEqual(simulate(doc), {
            "starts": [[0, "job", 1, 0], [10, "job", 2, 7]],
            "failures": [[2, "job", 1, 7]], "holds": [],
            "state": {"job": ["succeeded", 2, None]}})

    def test_limit_one_and_cancel_running_at_zero(self):
        doc = {"jobs": {"x": [1, 1, 1], "y": [1, 1, 2]}, "until": 0,
               "actions": [[0, "pause", "hold"], [0, "fail", "x", 1],
                           [0, "cancel", "y"], [0, "fail", "y", 1],
                           [0, "reload"], [0, "succeed", "x", 1]]}
        self.assertEqual(simulate(doc), {
            "starts": [[0, "x", 1, 0], [0, "y", 1, 0]],
            "failures": [[0, "x", 1, None]], "holds": ["hold"],
            "state": {"x": ["exhausted", 1, None], "y": ["cancelled", 1, None]}})
