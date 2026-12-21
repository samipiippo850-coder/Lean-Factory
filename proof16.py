"""Only trusted theorem statements may enter the Lean frontend."""
from __future__ import annotations
import hashlib, json, re, subprocess
from pathlib import Path
from dataclasses import dataclass
import gymnasium as gym
from runtime25 import HEADER, ENV, ROOT, M, LEAN
from pantograph_backend import Pantograph, EXE
from runtime25 import TACTICS
MENU=[x for x in TACTICS if x not in ['linarith only','norm_num1']]

HEADER='import Mathlib.Tactic.FailIfNoProgress\n'+HEADER
BASE=tuple(MENU)+('apply And.intro','exact Nat.add_comm _ _','exact Nat.mul_comm _ _','norm_cast','contradiction','intro','left','right')
GRAMMAR="""Return one tactic only. No combined commands. Choices: """+', '.join(BASE)+""".
With local names: norm_num [h₀, h₁], simp [h₀], rw [h₀, ← h₁], norm_num at h₀ h₁,
linarith [h₀], nlinarith [h₀], exact h₀, apply h₀, cases h₀, subst x, use 2.
Use BACK only when allowed. Use actual local names, not the example names."""
NAME=r"[^\W\d][\w'₀-₉]*"
class Rejected(ValueError):pass
class ToolFault(RuntimeError):pass

from tactics21 import extended,EXTRA

def parse(raw,names,expanded=False):
    if expanded:
        action=extended(raw,names)
        if action:return action
    return parse_original(raw,names)

def parse_original(raw,names):
    """Narrow Lean grammar. Never interpolate model text directly into Lean code."""
    if not isinstance(raw,str) or len(raw)>512:raise Rejected('Expected a short tactic')
    s=raw.strip().removeprefix('by ').strip()
    if s in BASE or s=='BACK':return s
    if re.fullmatch(r'use -?[0-9]{1,8}',s):return s
    def local(v):
        if not re.fullmatch(NAME,v) or v not in names:raise Rejected('Unknown or inaccessible local name')
        return v
    m=re.fullmatch(r'(exact|apply|cases|subst) (.+)',s)
    if m:return m[1]+' '+local(m[2])
    m=re.fullmatch(r'(norm_num|norm_cast|simp|ring_nf) at ([^\r\n]+)',s)
    if m:
        xs=m[2].split()
        if not 1<=len(xs)<=16:raise Rejected('Expected up to 16 local names')
        return m[1]+' at '+' '.join(local(x) for x in xs)
    m=re.fullmatch(r'(norm_num|simp|rw|linarith|nlinarith) *\[([^\r\n]+)\]',s)
    if m:
        args=[]
        for x in m[2].split(','):
            v=x.strip()
            rev=m[1]=='rw' and v.startswith('←')
            args.append(('← ' if rev else '')+local(v[1:].strip() if rev else v))
        if len(args)<=16:return m[1]+' ['+', '.join(args)+']'
    raise Rejected('Not in the supported single-tactic grammar. No Lean call made.')

def digest(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()

def signature(goals):
    # Compare the actual serialized expressions, including local definitions and all goals.
    # Ignore temporary goal IDs and normalize only free-variable identifiers.
    result=[]
    for g in goals:
        ids={v['name']:str(i) for i,v in enumerate(g['vars'])}
        def expr(e):
            if e is None:return None
            if not e.get('sexp'):raise ToolFault('Missing structured Lean expression')
            return re.sub(r'\(:fv ([^() ]+)\)',lambda m:'(:fv '+ids.get(m[1],m[1])+')',e['sexp'])
        result.append([[(v['userName'],v.get('isInaccessible'),expr(v.get('type')),expr(v.get('value'))) for v in g['vars']],
                       expr(g['target']),g.get('isConversion')])
    return digest(result)

def display(goals):
    def var(v):
        return v['userName']+' : '+v.get('type',{}).get('pp','?')+(' := '+v['value']['pp'] if v.get('value') else '')
    return '\n\n'.join('\n'.join([var(v) for v in g['vars']]+['⊢ '+g['target']['pp']]) for g in goals)

@dataclass(frozen=True)
class Config:
    budget:int=8
    reserve:int=3
    failures:int=2
    auto:bool=True
    expanded:bool=False
    def __post_init__(self):
        if not 1<=self.budget<=128 or self.reserve<1 or self.failures<1:raise ValueError('Invalid budget or rollback policy')

def fingerprint():
    paths=[Path(__file__),ROOT/'tactics21.py',ROOT/'tactics22.py',ROOT/'pantograph_backend.py',ROOT/'runtime25.py',
           M/'lake-manifest.json',M/'lean-toolchain',EXE,LEAN]
    for line in HEADER.splitlines():
        if line.startswith('import '):
            paths.append(M/'.lake/build/lib/lean'/('/'.join(line.split()[1].split('.'))+'.olean'))
    return dict(schema=16,lean=subprocess.check_output([LEAN,'--version'],text=True).strip(),header=HEADER,
                artifacts={str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.exists()})

def frame(sid,goals):
    return dict(sid=sid,goals=goals,key=signature(goals),state=display(goals),errors=[],withdrawn=[],strikes=0)

class Engine:
    """One REPL per worker. State ids and transition cache never cross REPLs or tasks."""
    def __init__(self):
        self.version=fingerprint()
        self.p=Pantograph(imports=['--maxHeartbeats=180000']+[l.split()[1] for l in HEADER.splitlines() if l.startswith('import ')],
                          search_path=ENV['LEAN_PATH'],timeout=240)
        self.ids=[];self.memo={};self.hits=0;self.generation=0
        try:self.p.cmd('options.set',printExprAST=True,automaticMode=True,noRepeat=False)
        except Exception:
            self.close()
            raise

    def close(self):self.p.close()

    def start(self,t):
        self.generation+=1
        self.memo.clear()
        if self.ids:self.p.cmd('goal.delete',stateIds=self.ids)
        # The frontend creates a single typed hole, never inheriting the placeholder theorem.
        doc=self.p.cmd('frontend.process',file=t['head']+' := by sorry\n',
            readHeader=False,inheritEnv=False,sorrys=True,invocations=False,newConstants=False,typeErrorsAsGoals=False)
        units=[u for u in doc['units'] if 'goalStateId' in u]
        if len(units)!=1 or any('error:' in msg for u in doc['units'] for msg in u['messages']):
            raise ToolFault(str(doc))
        sid=units[0]['goalStateId'];self.ids=[sid]
        goals=units[0]['goals']
        if not goals:raise ToolFault('Missing root goal')
        return frame(sid,goals)

    def apply(self,current,a):
        k=(current['sid'],current['key'],a)
        if k in self.memo:
            self.hits+=1
            return self.memo[k]
        # Mathlib checks the target and context at reducible transparency before
        # Pantograph requests an assignment for the parent goal.
        r=self.p.cmd('goal.tactic',stateId=current['sid'],goalId=0,tactic='fail_if_no_progress ('+a+')')
        if r.get('hasUnsafe') or r.get('hasSorry'):raise ToolFault('Unverified proof term')
        if 'nextStateId' not in r:
            if r.get('parseError'):raise ToolFault('Supported tactic did not parse: '+r['parseError'])
            msg='\n'.join(r.get('messages',[]))
            if not msg or any(v in msg.lower() for v in ('heartbeat','timeout','timed out','out of memory','stack overflow','panic')):
                raise ToolFault(str(r))
            result=(None,None,msg)
        else:
            sid=r['nextStateId'];self.ids.append(sid)
            if not r['goals']:
                audit=self.p.cmd('goal.print',stateId=sid,rootExpr=True)
                if not audit.get('root') or any(audit.get(f,True) for f in ['rootHasSorry','rootHasUnsafe','rootHasMVar']):
                    raise ToolFault('Unresolved final Lean term')
            result=(sid,r['goals'],'')
        self.memo[k]=result
        return result

class ProofEnv(gym.Env):
    """One trusted theorem at a time. UTF-8 byte observations and actions, raw text via submit."""
    metadata={'render_modes':['ansi']}
    def __init__(self,task,config=None,engine=None,render_mode=None,reward_fn=None):
        self.reward_fn=reward_fn
        self.task=task;self.config=config or Config();self.engine=engine
        self.owner=engine is None
        self.observation_space=gym.spaces.Sequence(gym.spaces.Discrete(256))
        self.action_space=gym.spaces.Sequence(gym.spaces.Discrete(256))
        self.render_mode=render_mode;self.closed=True

    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed)
        self.closed=True
        if self.engine is None:self.engine=Engine()
        self.stack=[self.engine.start(self.task)]
        self.generation=self.engine.generation
        self.path=[];self.events=[];self.solved=False;self.closed=False
        return tuple(self.message().encode()),self.info()

    @property
    def remaining(self):return self.config.budget-len(self.events)
    @property
    def can_back(self):return bool(self.path) and self.remaining>self.config.reserve and not self.closed

    def info(self):
        f=self.stack[-1]
        return dict(goal=f['state'],state_key=f['key'],path=self.path.copy(),remaining=self.remaining,
                    can_back=self.can_back,solved=self.solved)
    def message(self):
        f=self.stack[-1]
        if self.solved:return 'Proof complete.'
        return '\n'.join([GRAMMAR+(EXTRA if self.config.expanded else ''),self.task['head']+' := by',f"Remaining actions: {self.remaining}/{self.config.budget}. BACK allowed: {self.can_back}",
            'Accepted: '+str(self.path),'Current goals:\n'+f['state'],
            'Failed here (action, class, full diagnostic): '+json.dumps(f['errors'],ensure_ascii=False),
            'Withdrawn branches (not failed tactics): '+str(f['withdrawn']),
            'Just restored parent: '+str(bool(self.events and self.events[-1]['undo'])),'Next tactic:'])

    def step(self,action):
        if not self.action_space.contains(action):raise ValueError('Expected a tuple of bytes')
        return self.submit(bytes(map(int,action)).decode('utf8','replace'))

    def submit(self,raw):
        if self.closed:raise RuntimeError('Reset required')
        if self.engine.generation!=self.generation:
            self.closed=True
            raise ToolFault('State expired. Reset the environment, or use one Engine per active episode.')
        before=self.stack[-1];a='';error='';undo='';reason=''
        names={v['userName'] for v in before['goals'][0]['vars'] if not v.get('isInaccessible')}
        try:
            a=parse(raw,names,self.config.expanded)
            if a=='BACK':
                if not self.can_back:raise Rejected('BACK requires a parent and reserved recovery budget')
                kind='back';reason='manual'
            else:
                sid,goals,error=self.engine.apply(before,a)
                if sid is None:kind='no_progress' if 'no progress made on' in error else 'lean_error'
                else:
                    child=frame(sid,goals)
                    if goals and any(child['key']==v['key'] for v in self.stack):
                        kind='no_progress';error='Same structured goal and local context as an ancestor'
                    else:
                        self.path.append(a);self.stack.append(child)
                        kind='progress' if goals else 'done'
        except Rejected as ex:
            kind='rejected';error=str(ex)
        except Exception as ex:
            self.closed=True
            raise ToolFault(f'Failed to execute {a}: {ex}') from ex
        failed=kind in ('rejected','lean_error','no_progress')
        if failed:
            before['errors'].append([a or raw,kind,error])
            before['strikes']+=1
            if self.config.auto and self.path and before['strikes']>=self.config.failures:
                reason='auto' if self.can_back else 'reserve_protected'
        if reason in ('auto','manual'):
            undo=self.path.pop();self.stack.pop()
            parent=self.stack[-1];parent['withdrawn'].append(undo);parent['strikes']=0
        self.solved=kind=='done'
        reward=1. if self.solved else (-.22 if failed else .04 if kind=='progress' else 0.)
        event=dict(raw=raw,action=a,kind=kind,status='fail' if failed else 'open' if kind=='progress' else kind,
                   before=before['state'],after=self.stack[-1]['state'],origin=before['key'],destination=self.stack[-1]['key'],
                   error=error,undo=undo,rollback=reason,remaining=self.remaining-1,reward=reward)
        if self.reward_fn is not None:
            event["reward"]=reward=float(self.reward_fn(event))
        self.events.append(event)
        truncated=not self.solved and self.remaining==0
        self.closed=self.solved or truncated
        return tuple(self.message().encode()),reward,self.solved,truncated,dict(**self.info(),event=event)

    def render(self):return self.message()
    def close(self):
        self.closed=True
        if self.engine and self.owner:self.engine.close();self.engine=None

gym.register('LeanFactory/Proof-v1',entry_point='proof16:ProofEnv')
