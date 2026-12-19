import unittest

from demo import PLAN
from lean_factory import LeanEnv, check


class EnvironmentTests(unittest.TestCase):
    def test_complete(self):
        with LeanEnv() as env:
            state, info = env.reset()
            self.assertTrue(env.observation_space.contains(state))
            self.assertEqual(bytes(state).decode(), info["goal"])
            for tactic in PLAN:
                state, reward, done, truncated, _ = env.step(env.actions.index(tactic))
            self.assertTrue(done)
            self.assertFalse(truncated)
            self.assertEqual(reward, 1.0)
            self.assertEqual(state, ())

    def test_rejection(self):
        with LeanEnv(budget=1) as env:
            state, _ = env.reset()
            after, _, done, truncated, info = env.step(env.actions.index("assumption"))
            self.assertEqual(state, after)
            self.assertTrue(info["error"])
            self.assertFalse(done)
            self.assertTrue(truncated)
            self.assertEqual(env.steps, [])

    def test_unknown(self):
        with self.assertRaises(ValueError):
            check(": True", ["sorry"])


if __name__ == "__main__":
    unittest.main()

