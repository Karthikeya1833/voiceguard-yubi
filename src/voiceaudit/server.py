"""Local audit console HTTP API; stdlib-only, bounded requests, no external calls."""
import argparse
import os, base64, hmac
from .copilot import answer, Unavailable
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from .store import Store, Conflict, parse_call
from .generator import build_call, GenConfig
from .invariants import INVARIANTS

STATIC=Path(__file__).with_name('static')

def handler(store):
    class Handler(BaseHTTPRequestHandler):
        def authorized(self):
            password=os.getenv('VOICEGUARD_PASSWORD','')
            if not password: return True
            expected='Basic '+base64.b64encode(('analyst:'+password).encode()).decode()
            return hmac.compare_digest(self.headers.get('Authorization','').encode(),expected.encode())
        def guard(self):
            if self.authorized(): return True
            self.send_response(401); self.send_header('WWW-Authenticate','Basic realm="VoiceGuard"'); self.send_header('Content-Length','0'); self.end_headers(); return False

        def send(self, status, body, mime='application/json'):
            raw=json.dumps(body).encode() if mime=='application/json' else body
            self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers(); self.wfile.write(raw)
        def do_GET(self):
            u=urlsplit(self.path); q=parse_qs(u.query); val=lambda k,d='':q.get(k,[d])[0]
            if u.path=='/api/health': self.send(200,{'status':'ok'}); return
            if not self.guard(): return
            try:
                if u.path=='/api/summary': self.send(200,store.summary())
                elif u.path=='/api/calls': self.send(200,store.list(val('verdict'),val('status'),val('q'),max(1,min(100,int(val('limit','50')))),max(0,int(val('offset','0')))))
                elif u.path=='/api/copilot/status': self.send(200,{'enabled':bool(os.getenv('GROQ_API_KEY'))})
                elif u.path=='/api/policies': self.send(200,[{'code':i.code,'severity':i.severity,'description':i.description} for i in INVARIANTS])
                elif u.path=='/api/benchmarks':
                    self.send(200,{p.stem:json.loads(p.read_text()) for p in sorted(Path('reports').glob('benchmark_*.json'))})
                elif u.path in ('/','/app.js','/style.css'):
                    f,m={'/':('index.html','text/html'),'/app.js':('app.js','application/javascript'),'/style.css':('style.css','text/css')}[u.path]; self.send(200,(STATIC/f).read_bytes(),m)
                else: self.send(404,{'error':'Not found'})
            except ValueError: self.send(400,{'error':'Invalid query'})
        def do_POST(self):
            if not self.guard(): return
            if self.headers.get('Sec-Fetch-Site') == 'cross-site': self.send(403,{'error':'Cross-site request denied'}); return
            try:
                if self.headers.get_content_type()!='application/json': raise ValueError('Use application/json')
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=5*1024*1024: raise ValueError('Request must be 1 byteâ€“5 MiB')
                d=json.loads(self.rfile.read(size))
                if not isinstance(d,dict): raise ValueError('Expected JSON object')
                if self.path=='/api/copilot': self.send(200,answer(store,d.get('question'),d.get('call_id')))
                elif self.path=='/api/audit':
                    rows=d.get('calls');
                    if not isinstance(rows,list) or not 1<=len(rows)<=1000: raise ValueError('Expected 1â€“1000 calls')
                    self.send(200,store.ingest([parse_call(x) for x in rows]))
                elif self.path=='/api/demo':
                    n=d.get('count',200); seed=d.get('seed',7)
                    if type(n) is not int or not 1<=n<=1000 or type(seed) is not int: raise ValueError('Invalid count or seed')
                    self.send(200,store.ingest((build_call(seed,i,GenConfig(violation_rate=.04,paraphrase_rate=.2))[0] for i in range(n)),'synthetic'))
                elif self.path=='/api/review':
                    store.review(d.get('id'),d.get('decision')); self.send(200,{'ok':True})
                else: self.send(404,{'error':'Not found'})
            except Unavailable as e: self.send(503,{'error':str(e)})
            except Conflict as e: self.send(409,{'error':str(e)})
            except (ValueError,TypeError,UnicodeError) as e: self.send(400,{'error':str(e)})
    return Handler

def main():
    p=argparse.ArgumentParser();p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=int(os.getenv('PORT','8000')));p.add_argument('--db',default=os.getenv('VOICEGUARD_DB','data/audit.db'));p.add_argument('--seed-demo',action='store_true');a=p.parse_args()
    Path(a.db).parent.mkdir(parents=True,exist_ok=True);store=Store(a.db)
    if a.seed_demo: store.ingest((build_call(7,i,GenConfig(violation_rate=.04,paraphrase_rate=.2))[0] for i in range(300)),'synthetic')
    print(f'VoiceGuard console: http://localhost:{a.port}',flush=True)
    ThreadingHTTPServer((a.host,a.port),handler(store)).serve_forever()
if __name__=='__main__': main()

