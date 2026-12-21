"""Finite single-tactic extension. No arbitrary Lean terms."""
import re
from tactics22 import extra,HELP
SIMPLE=set('split congr ext subst_vars exfalso trivial decide norm_num1 simp_all tauto aesop push_neg by_contra'.split())
SIMPLE.update(['simp at *','norm_num at *','norm_cast at *','ring_nf at *'])
EXTRA='\nExtended choices: '+', '.join(sorted(SIMPLE))+'. Also intro h, exact ⟨h₁, h₂⟩, rcases h with ⟨a, b⟩, rw [h] at h₂, simp [h] at *, linarith only [h], nlinarith [h.symm], exact h.1. Use only names in scope for premises.'
def extended(s,names):
    if not isinstance(s,str) or len(s)>512:return
    s=s.strip().removeprefix('by ').strip()
    if not s or any(x in s for x in ('\n','\r',';','#','--','/-','-/')):return
    if s in SIMPLE or extra(s,names):return s
    new=r'[A-Za-z][A-Za-z0-9_₀-₉]{0,24}'
    if re.fullmatch(r'intro(?: '+new+'){1,4}',s) or re.fullmatch(r'congr [1-4]',s):return s
    def local(x):return x in names and bool(re.fullmatch(r'[^\W\d][\w₀-₉]*',x))
    def term(x):
        return local(x) or (x.endswith(('.symm','.1','.2')) and local(x.rsplit('.',1)[0]))
    m=re.fullmatch(r'(exact|apply) (.+)',s)
    if m and term(m[2]):return s
    m=re.fullmatch(r'rcases (\w+) with ⟨('+new+'), *('+new+')⟩',s)
    if m and local(m[1]):return s
    m=re.fullmatch(r'(simp|simp only|rw|norm_num|linarith|linarith only|nlinarith|nlinarith only|simp_all) *\[([^\[\]]+)\](?: at (.+))?',s)
    if m:
        args=[a.strip() for a in m[2].split(',')]
        if not 1<=len(args)<=16:return
        if not all(term(a) or (m[1]=='rw' and a.startswith('←') and term(a[1:].strip())) for a in args):return
        if m[3] and (m[1] not in ('rw','simp','simp only','norm_num') or not (m[3]=='*' or all(local(a) for a in m[3].split(' ')))):return
        return s
    m=re.fullmatch(r'exact ⟨(.+?), *(.+?)⟩',s)
    if m:
        def atom(a):
            if term(a):return True
            t=re.fullmatch(r'(\w+) [+-] [0-9]{1,8}',a)
            if t:return local(t[1])
            t=re.fullmatch(r'by (?:n?linarith|norm_num|simp)(?: \[(\w+)\])?',a)
            return bool(t and (not t[1] or local(t[1])))
        if all(atom(a) for a in m.groups()):return s


EXTRA+=HELP
