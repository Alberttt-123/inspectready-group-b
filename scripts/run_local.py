"""Local-only gateway and three independent service processes. No Docker needed."""
import os,sys,subprocess,time,secrets,socket
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import requests
ROOT=Path(__file__).resolve().parent.parent
os.chdir(ROOT)
class Proxy(BaseHTTPRequestHandler):
    def do_GET(self): self.forward()
    def do_POST(self): self.forward()
    def do_PUT(self): self.forward()
    def forward(self):
        port=8002 if self.path.startswith('/api/datasets') else 8003 if self.path.startswith('/api/analyses') else 8001
        # Rows endpoint is service-to-service only, not a browser route.
        if '/rows' in self.path: self.send_error(403); return
        try:
            r=requests.request(self.command,f'http://127.0.0.1:{port}'+self.path,data=self.rfile.read(int(self.headers.get('Content-Length',0))),headers={k:v for k,v in self.headers.items() if k.lower() not in ['host','connection']},timeout=180)
            self.send_response(r.status_code)
            for k,v in r.headers.items():
                if k.lower() not in ['transfer-encoding','connection','content-length','server','date']: self.send_header(k,v)
            self.send_header('Content-Length',str(len(r.content)));self.end_headers();self.wfile.write(r.content)
        except requests.RequestException: self.send_error(502,'Application service unavailable')
if __name__=='__main__':
    # Fail before starting children rather than mixing with unrelated processes.
    for port in (8001,8002,8003,8080):
        with socket.socket() as probe:
            try: probe.bind(('127.0.0.1',port))
            except OSError: raise SystemExit(f'Port {port} is already in use. Stop the previous preview or choose another environment.')
    children=[]; env=os.environ.copy();env['INTERNAL_TOKEN']=env.get('INTERNAL_TOKEN') or secrets.token_hex(24)
    try:
        for service,port in [('profile',8001),('dataset',8002),('analysis',8003)]:
            children.append(subprocess.Popen([sys.executable,'-m','app.server'],env={**env,'SERVICE':service,'PORT':str(port)}))
        for _ in range(40):
            if any(child.poll() is not None for child in children):
                raise RuntimeError('An application process exited during startup.')
            try:
                if all(requests.get(f'http://127.0.0.1:{port}/health',timeout=1).status_code==200 for port in (8001,8002,8003)):
                    break
            except requests.RequestException: pass
            time.sleep(.5)
        else: raise RuntimeError('Services did not become ready within the startup window.')
        print('InspectReady: http://127.0.0.1:8080',flush=True)
        ThreadingHTTPServer(('127.0.0.1',8080),Proxy).serve_forever()
    finally:
        for child in children: child.terminate()
        for child in children: child.wait()
