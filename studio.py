"""Local UI for the public Lean Factory example."""
import subprocess

import streamlit as st

from lean_factory import LeanEnv, EXAMPLE

st.set_page_config(page_title="Lean Factory", layout="wide")
st.caption("LEAN FACTORY  /  PROOF WORKSPACE")
st.title("Interactive proof")
st.code("example " + EXAMPLE + " := by", language="lean")


def reset():
    env = LeanEnv()
    env.reset()
    st.session_state.update(env=env, history=[])


try:
    if st.button("Restart proof") or "env" not in st.session_state:
        reset()
    env = st.session_state.env
    history = st.session_state.history
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Goals")
        area = st.empty()
        with st.form("step"):
            tactic = st.selectbox("Next tactic", env.actions)
            if st.form_submit_button("Check with Lean", disabled=env.closed):
                with st.spinner("Checking proof…"):
                    _, _, _, _, info = env.step(env.actions.index(tactic))
                    history.append(info)
        if not env.goal:
            area.success("Lean accepted the proof.")
        else:
            area.code(env.goal, language="text")
        if history and history[-1]["error"]:
            st.warning(history[-1]["error"])
        if env.closed and env.goal:
            st.info("Step budget reached. Restart to try again.")
    with right:
        st.subheader("Accepted steps")
        proof = "example " + EXAMPLE + " := by\n" + "".join("  " + s + "\n" for s in env.steps)
        st.code(proof, language="lean")
        if not env.goal:
            st.download_button("Download proof", proof, "Proof.lean")
        st.subheader("History")
        for n, event in reversed(list(enumerate(history, 1))):
            with st.expander(f"{n} · {event['tactic']} · {event['status']}"):
                st.code(event["error"] or event["goal"] or "No goals", language="text")
except (OSError, subprocess.TimeoutExpired, RuntimeError, ValueError) as exc:
    st.error(f"Check the local Lean installation and restart the app. {exc}")

