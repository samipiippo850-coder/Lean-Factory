"""A small Gymnasium interface to the local Lean 4 compiler."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

import gymnasium as gym
import numpy as np


TACTICS = ("intro", "assumption", "apply And.intro", "left", "right", "rfl")
EXAMPLE = "(A B C : Prop) : A → B → B ∧ (A ∨ C)"


def check(statement: str, steps: list[str]) -> tuple[str, str]:
    """Compile a trusted local statement with a fixed tactic vocabulary."""
    if any(step not in TACTICS for step in steps):
        raise ValueError("Unknown tactic")
    body = "\n".join("  " + s for s in (steps or ["skip"]))
    source = f"example {statement} := by\n{body}\n"
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "Proof.lean"
        path.write_text(source, encoding="utf-8")
        result = subprocess.run(
            [os.getenv("LEAN_BIN") or "lean", "--json", str(path)],
            capture_output=True, encoding="utf-8", timeout=30,
        )
    if result.returncode not in (0, 1) or result.stderr.strip():
        raise RuntimeError(result.stderr or result.stdout or "Lean did not finish")
    messages = [json.loads(s) for s in result.stdout.splitlines() if s.strip()]
    errors = [m for m in messages if m["severity"] == "error"]
    if any("sorry" in m["data"] for m in messages):
        raise ValueError("Incomplete proofs are not accepted")
    if not errors and result.returncode == 0:
        return "done", ""
    if not errors:
        raise RuntimeError("Lean failed without a diagnostic")
    if len(errors) == 1 and errors[0].get("kind") == "Tactic.unsolvedGoals":
        return "open", errors[0]["data"].removeprefix("unsolved goals\n")
    return "fail", "\n".join(m["data"] for m in errors)


class LeanEnv(gym.Env):
    """Each discrete action requests one tactic. Observations are UTF-8 bytes."""

    metadata = {"render_modes": ["ansi"]}
    actions = TACTICS

    def __init__(self, statement=EXAMPLE, budget=20, render_mode=None):
        if type(budget) is not int or budget < 1:
            raise ValueError("Expected a positive step budget")
        if render_mode not in (None, "ansi"):
            raise ValueError("Unsupported render mode")
        self.statement = statement
        self.budget = budget
        self.render_mode = render_mode
        self.action_space = gym.spaces.Discrete(len(self.actions))
        self.observation_space = gym.spaces.Sequence(gym.spaces.Discrete(256))
        self.closed = True
        self.goal = ""

    def _observe(self):
        return tuple(self.goal.encode("utf-8"))

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.closed = True
        status, goal = check(self.statement, [])
        if status != "open":
            raise ValueError(goal or "Expected an open theorem")
        self.goal = goal
        self.steps = []
        self.used = 0
        self.closed = False
        return self._observe(), {"goal": goal}

    def step(self, action):
        if self.closed:
            raise RuntimeError("Call reset before starting a new proof")
        if isinstance(action, np.integer):
            action = int(action)
        if type(action) is not int or not self.action_space.contains(action):
            raise ValueError("Invalid action")
        tactic = self.actions[action]
        status, message = check(self.statement, self.steps + [tactic])
        self.used += 1
        if status != "fail":
            self.steps.append(tactic)
            self.goal = message
        terminated = status == "done"
        truncated = not terminated and self.used >= self.budget
        self.closed = terminated or truncated
        info = dict(status=status, tactic=tactic, goal=self.goal,
                    error=message if status == "fail" else "")
        return self._observe(), float(terminated), terminated, truncated, info

    def render(self):
        if self.render_mode == "ansi":
            return self.goal

    def close(self):
        self.closed = True

