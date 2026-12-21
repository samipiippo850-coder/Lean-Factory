import re,time
from proof16 import ProofEnv,Config

def prepare(d):
    agents=d['agents']
    if not isinstance(agents,list) or not 1<=len(agents)<=3 or len(set(agents))!=len(agents) or not set(agents)<={'focus','dfs','qwen'}:raise ValueError()
    domain={'Nat':'ℕ','Int':'ℤ','Real':'ℝ'}[d['domain']]
    s=d['formula'].strip()
    for a,b in [('<->','↔'),('->','→'),('<=','≤'),('>=','≥'),('!=','≠'),('&&','∧'),('||','∨'),('!','¬')]:s=s.replace(a,b)
    if not re.fullmatch(r'[a-zA-Z0-9 ()→↔∧∨¬≤≥≠=<>+*^-]{1,160}',s) or re.search(r'[a-zA-Z]{2}|--|\d{5}',s):raise ValueError()
    tokens=re.findall(r'\d+|[^ ]',s)
    if len(tokens)>48 or s.count('^')>2 or s.count('(')>8:raise ValueError()
    for i,t in enumerate(tokens):
        if t=='^' and (i+1==len(tokens) or tokens[i+1] not in ('2','3') or '^' in tokens[i+1:]):raise ValueError()
    params=''
    for pattern,typ in [(r'[A-Z]','Prop'),(r'[a-z]',domain)]:
        names=sorted(set(re.findall(pattern,s)))
        if names:params+=' ('+' '.join(names)+' : '+typ+')'
    return dict(name='showcase_goal',head='theorem showcase_goal'+params+' : '+' '.join(tokens)),agents

def choose(env,agent):
    f=env.stack[-1]
    g=f['goals'][0]
    t=g['target']['pp']
    hyps=[v['type']['pp'] for v in g['vars'] if not v.get('isInaccessible')]
    op=None
    depth=0
    for i,c in enumerate(t):
        depth+=(c=='(')-(c==')')
        if not depth and c in '→↔∨∧' and (not op or '→↔∨∧'.index(c)<'→↔∨∧'.index(op)):op=c;pos=i
    if op=='→':moves=['intro h'+str(len(env.path)+1)]
    elif op=='∨':
        moves=['left','right']
        if agent=='focus' and t[pos+1:].strip() in hyps:moves.reverse()
    elif op in ('∧','↔'):moves=['constructor']
    elif re.fullmatch('[A-Z]',t):moves=['assumption','simp_all']
    else:
        moves=['assumption'] if t in hyps else []
        moves+=['simp','omega','ring','norm_num','linarith','nlinarith'] if agent=='dfs' else ['ring','omega','simp','norm_num','linarith','nlinarith']
    tried=set(f['withdrawn'])|{e[0] for e in f['errors']}
    return next((a for a in moves if a not in tried),'BACK' if env.can_back else None)

def prove(engine,task,agent,send):
    env=ProofEnv(task,Config(budget=14,reserve=2,failures=2,auto=True,expanded=True),engine)
    try:
        send(agent=agent,head=task['head'])
        env.reset()

        while not env.closed:
            if agent=='qwen':
                from qwen25 import next_move
                try:action=next_move(env,send)
                except Exception:
                    send(final='offline',script='')
                    return
            else:action=choose(env,agent)
            if not action:break
            send(trying=action)
            time.sleep(.48)
            env.submit(action)
            x=env.events[-1]
            send(step={k:x[k] for k in ('raw','kind','before','after','undo')})
            time.sleep(.32)
        verified=False
        if env.solved:
            send(checking=True)
            script=task['head']+' := by\n  '+'\n  '.join(env.path)
            doc=engine.p.cmd('frontend.process',file=script+'\n#print axioms showcase_goal\n',readHeader=False,inheritEnv=False,sorrys=True,invocations=False,newConstants=False,typeErrorsAsGoals=False)
            msgs='\n'.join(m for u in doc['units'] for m in u['messages'])
            verified='axiom' in msgs and 'showcase_goal' in msgs and 'sorryAx' not in msgs and 'error:' not in msgs and not any('goalStateId' in u for u in doc['units'])
        send(final='verified' if verified else 'invalid' if env.solved else 'open',script=script if verified else '')
    finally:env.close()
