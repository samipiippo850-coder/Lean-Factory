"""Pantograph v4.19 native REPL. One serial session per environment."""
import json,os,queue,subprocess,threading
from runtime25 import ROOT,LEAN,PANTOGRAPH

EXE=PANTOGRAPH/'.lake/build/bin'/('repl.exe' if os.name=='nt' else 'repl')

def pump(stream,lines):
    try:
        for line in stream:lines.put(line)
    finally:lines.put(None)

class Pantograph:
    def __init__(self, *, imports=None, search_path=None, timeout=20):
        self.timeout=timeout
        env=os.environ.copy()
        env['PATH']=str(LEAN.parent)+os.pathsep+env['PATH']
        env['LEAN_PATH']=os.pathsep.join(filter(None,[search_path,str(LEAN.parent.parent/'lib/lean')]))
        modules=imports or ['Init']
        args=[EXE,*modules]
        if not EXE.exists():
            env['LEAN_PATH']=str(PANTOGRAPH/'.lake/build/lib/lean')+os.pathsep+env['LEAN_PATH']
            args=[LEAN,'--run',PANTOGRAPH/'Main.lean',*modules]
        self.proc=subprocess.Popen(args,cwd=ROOT,env=env,stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',bufsize=1,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        from collections import deque
        self.diagnostics=deque(maxlen=40)
        self.panics=0
        self.lines=queue.Queue()
        threading.Thread(target=pump,args=(self.proc.stdout,self.lines),daemon=True).start()
        self.ids=[]
        try:
            line=self.read()
            if line!='ready.':raise RuntimeError(line)
        except Exception:
            self.close()
            raise
    def read(self):
        try:line=self.lines.get(timeout=self.timeout)
        except queue.Empty:
            self.close()
            raise TimeoutError('Pantograph timeout')
        if line is None:raise RuntimeError(f'Pantograph exited: {self.proc.poll()}')
        return line.strip()
    def cmd(self,cmd,**kwargs):
        self.proc.stdin.write(cmd+' '+json.dumps(kwargs,ensure_ascii=False)+'\n')
        self.proc.stdin.flush()
        prior=self.panics
        for _ in range(128):
            line=self.read()
            if line.startswith('{'):
                result=json.loads(line)
                break
            if "PANIC" in line.upper():self.panics+=1
            self.diagnostics.append(line)
        else:
            self.close()
            raise RuntimeError('Pantograph protocol lost')
        if prior!=self.panics:raise RuntimeError('Lean PANIC during '+cmd)
        if 'error' in result:raise RuntimeError(str(result))
        return result
    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        self.proc.stdin.close()
        self.proc.stdout.close()
