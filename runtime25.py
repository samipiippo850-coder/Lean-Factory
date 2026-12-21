import os, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parent
M=Path(os.getenv('MATHLIB_DIR',ROOT/'.tools/mathlib')).resolve()
PANTOGRAPH=Path(os.getenv('PANTOGRAPH_DIR',ROOT/'.tools/Pantograph')).resolve()
LEAN=Path(os.getenv('LEAN_BIN') or subprocess.check_output(['elan','which','lean'],cwd=ROOT,text=True).strip()).resolve()
ENV=dict(os.environ,LEAN_PATH=os.pathsep.join(str(x/'.lake/build/lib/lean') for x in [M,*sorted((M/'.lake/packages').glob('*'))]))
HEADER="""import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity
set_option maxHeartbeats 180000
set_option linter.unusedVariables false
"""
TACTICS=['norm_num','linarith','nlinarith','ring','omega','decide','positivity','simp','norm_num at *','ring_nf','field_simp','constructor','rfl','assumption','linarith only','simp_all','norm_num1']
