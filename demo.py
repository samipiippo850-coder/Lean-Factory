"""Run an illustrative scripted policy without a model or network service."""
from lean_factory import LeanEnv

PLAN = ("intro", "intro", "apply And.intro", "assumption", "left", "assumption")


def main():
    with LeanEnv() as env:
        _, info = env.reset()
        print(info["goal"])
        for tactic in PLAN:
            _, _, done, limit, info = env.step(env.actions.index(tactic))
            print(f"\n> {tactic}\n{info['error'] or info['goal']}")
            if done:
                print("Proof accepted by Lean.")
                return
            if limit:
                break
        raise RuntimeError("Proof incomplete")


if __name__ == "__main__":
    main()

