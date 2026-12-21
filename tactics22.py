"""Additional closed grammar; no free-form terms or rewriting model output."""
import re

HELP='\nMore choices: nlinarith [sq_nonneg (a - b)], linarith [mul_self_nonneg a], exact And.intro h₁ h₂, exact Or.inl h, exact Or.inr h, use 3, 4, norm_num at h ⊢, rw [h] at h₂ ⊢. Replace examples with in-scope names.'

def extra(s,names):
    def local(t):return t in names and bool(re.fullmatch(r'[^\W\d][\w₀-₉]*',t))
    m=re.fullmatch(r'(?:n?linarith)(?: only)? \[(.+)\]',s)
    if m:
        def premise(a):
            if local(a):return True
            p=re.fullmatch(r'(?:sq_nonneg|mul_self_nonneg) (?:(\w+)|\((\w+) [+-] (\w+)\))',a)
            return p and all(local(k) for k in p.groups() if k)
        args=m[1].split(', ')
        if len(args)<=8 and all(map(premise,args)):return s
    m=re.fullmatch(r'exact (?:And\.intro (\w+) (\w+)|Or\.in[lr] (\w+))',s)
    if m and all(local(k) for k in m.groups() if k):return s
    if re.fullmatch(r'use -?\d{1,8}(?:, -?\d{1,8}){1,3}',s,re.ASCII):return s
    m=re.fullmatch(r'(?:(?:simp|norm_num|norm_cast|ring_nf)|rw \[(?:← )?(\w+)\]) at (.+) ⊢',s)
    if m and (not m[1] or local(m[1])) and 1<=len(m[2].split(' '))<=8 and all(local(t) for t in m[2].split(' ')):return s
