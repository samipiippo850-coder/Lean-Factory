from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import threading,json,sys,webbrowser
from proof16 import Engine
root=Path(__file__).resolve().parent
host='127.0.0.1:8628'
lock=threading.Lock()
engine=None
state='loading'
def warm():
    global engine,state
    try:
        engine=Engine()
        state='ready'
    except Exception:state='error'
    print(state,flush=True)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,status,data=b'',mime='text/plain'):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; img-src data:")
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host')!=host:return self.reply(403)
        if self.path=='/status':return self.reply(200,('busy' if lock.locked() else state).encode())
        if self.path=='/cloud':
            from qwen25 import status
            return self.reply(200,status().encode())
        file={'/':'live25.html','/offline':'examples/offline.html'}.get(self.path)
        if not file or not (root/file).is_file():return self.reply(404)
        self.reply(200,(root/file).read_bytes(),'text/html')
    def do_POST(self):
        if self.path!='/prove' or self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('Content-Type')!='application/json':return self.reply(403)
        try:
            self.connection.settimeout(8)
            n=int(self.headers['Content-Length'])
            if not 0<n<=4096:raise ValueError()
            from arena25 import prepare,prove
            task,agents=prepare(json.loads(self.rfile.read(n)))
        except Exception:return self.reply(400)
        if 'qwen' in agents:
            from qwen25 import configured
            if not configured():return self.reply(412)
        if state!='ready' or not lock.acquire(False):return self.reply(503)
        def send(**obj):
            self.wfile.write((json.dumps(obj,ensure_ascii=False)+'\n').encode())
            self.wfile.flush()
        try:
            self.reply(200,mime='application/x-ndjson')
            for agent in agents:
                try:prove(engine,task,agent,send)
                except (BrokenPipeError,ConnectionResetError):return
                except Exception:send(final='fault',script='')
            send(end=True)
        except OSError:pass
        except Exception:send(problem='Lean 未能处理当前目标，请检查类型、括号或简化表达式。')
        finally:lock.release()
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8628),Handler)
    threading.Thread(target=warm,daemon=True).start()
    if '--warm' in sys.argv:
        from qwen25 import warm_sampler
        warm_sampler()
    if '--open' in sys.argv:webbrowser.open('http://'+host)
    server.serve_forever()
