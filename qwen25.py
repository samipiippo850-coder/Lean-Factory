"""Server-only sampling. No training or run history is exposed to clients."""
import json, time, concurrent.futures as cf
state="idle"
last_ok=0.0
import os
from proof16 import parse, Rejected, GRAMMAR
def configured():
    return bool(os.getenv('QWEN_BASE_MODEL','').startswith('Qwen/') and os.getenv('QWEN_CHECKPOINT'))

pool=cf.ThreadPoolExecutor(max_workers=1)
client=None
pending=None

def connect():
    global client
    import pytrio as sdk
    if client is None:
        model=os.environ['QWEN_BASE_MODEL']
        checkpoint=os.environ['QWEN_CHECKPOINT']
        if not checkpoint or not model.startswith('Qwen/'):raise ValueError()
        svc=sdk.ServiceClient()
        sampler=svc.create_sampling_client(base_model=model,model_path=checkpoint)
        client=svc,sampler,sampler.get_tokenizer()
    return client

def status():
    if not configured():return "unconfigured"
    if state=='ok' and time.monotonic()-last_ok>300:return 'stale'
    return state

def initialise():
    global state
    state='warming'
    try:
        connect()
        state='loaded'
    except Exception as ex:
        print('Sampler initialization:',type(ex).__name__,flush=True)
        state='error'

def warm_sampler():
    # Open the existing sampler only. Never send a theorem or sample during startup.
    if configured():pool.submit(initialise)

def sample(prompt):
    global client,state,last_ok
    state='asking'
    try:
        raw=_request(prompt)
    except Exception as ex:
        print('Sampling:',type(ex).__name__,flush=True)
        client=None
        state='error'
        raise
    state='ok'
    last_ok=time.monotonic()
    return raw

def _request(prompt):
    import pytrio as sdk
    _,sampler,tok=connect()
    ids=list(tok.apply_chat_template([dict(role='user',content=prompt)],tokenize=True,add_generation_prompt=True,enable_thinking=False))
    result=sampler.sample(prompt=sdk.ModelInput.from_ints(ids),num_samples=1,sampling_params=sdk.SamplingParams(max_tokens=64,temperature=.25)).result(timeout=55)
    return tok.decode(list(result.sequences[0].tokens),skip_special_tokens=True).strip()

def next_move(env,send):
    global pending
    if pending and not pending.done():raise TimeoutError()
    f=env.stack[-1]
    # Only public goals and canonical actions. No raw diagnostics or private examples.
    prompt='\n'.join([GRAMMAR,env.task['head']+' := by',f'Remaining actions: {env.remaining}/{env.config.budget}. BACK allowed: {env.can_back}',
        'Accepted: '+str(env.path),'Current goals:\n'+f['state'],
        'Failed here (action, class, full diagnostic): '+json.dumps([e[:2] for e in f['errors']],ensure_ascii=False),
        'Withdrawn branches (not failed tactics): '+str(f['withdrawn']),
        'Just restored parent: '+str(bool(env.events and env.events[-1]['undo'])),'Next tactic:'])
    send(thinking=True)
    pending=pool.submit(sample,prompt)
    for _ in range(50):
        if cf.wait([pending],timeout=3).done:break
        send(thinking=True)
    else:raise TimeoutError()
    raw=pending.result()
    names={v['userName'] for v in f['goals'][0]['vars'] if not v.get('isInaccessible')}
    try:
        tactic=parse(raw,names,True)
        if tactic.startswith('exact ⟨'):raise Rejected()
        return tactic
    except (Rejected,ValueError):return '未支持的动作'
