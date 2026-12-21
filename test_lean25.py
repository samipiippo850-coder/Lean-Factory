"""Opt-in end-to-end checks with a real local Lean REPL. No network calls."""
import os
import unittest
from arena25 import prepare, prove
from proof16 import Engine

@unittest.skipUnless(os.getenv("RUN_LEAN25") == "1", "requires Mathlib and Pantograph")
class LiveTests(unittest.TestCase):
    def test_proofs(self):
        engine = Engine()
        try:
            for formula, agent, status, undos in [
                ("x * y = y * x", "focus", "verified", 0),
                ("P -> Q || P", "dfs", "verified", 1),
                ("P -> Q", "focus", "open", 1),
            ]:
                with self.subTest(formula=formula):
                    task, _ = prepare(dict(formula=formula, agents=[agent], domain="Nat"))
                    events = []
                    prove(engine, task, agent, lambda **event: events.append(event))
                    self.assertEqual(events[-1]["final"], status)
                    self.assertEqual(sum(bool(x.get("step", {}).get("undo")) for x in events), undos)
        finally:
            engine.close()
