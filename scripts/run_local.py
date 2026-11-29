"""Local-only gateway and four independent service processes. No Docker needed."""

import os
import secrets
import socket
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import requests


ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)

HOST = '127.0.0.1'
GATEWAY_PORT = 8080
SERVICES = {
    'profile': 8001,
    'dataset': 8002,
    'analysis': 8003,
    'actions': 8004,
}
API_SERVICES = {
    '/api/datasets': 'dataset',
    '/api/analyses': 'analysis',
    '/api/actions': 'actions',
}


class Proxy(BaseHTTPRequestHandler):
    def do_GET(self):
        self.forward()

    def do_POST(self):
        self.forward()

    def do_PUT(self):
        self.forward()

    def forward(self):
        path = urlsplit(self.path).path

        # Rows endpoint is service-to-service only, not a browser route.
        if '/rows' in path:
            self.send_error(403)
            return

        port = SERVICES['profile']
        for prefix, service in API_SERVICES.items():
            if path == prefix or path.startswith(prefix + '/'):
                port = SERVICES[service]
                break

        try:
            response = requests.request(
                self.command,
                f'http://{HOST}:{port}' + self.path,
                data=self.rfile.read(int(self.headers.get('Content-Length', 0))),
                headers={
                    key: value
                    for key, value in self.headers.items()
                    if key.lower() not in {'host', 'connection'}
                },
                timeout=180,
            )
        except requests.RequestException:
            self.send_error(502, 'Application service unavailable')
            return

        self.send_response(response.status_code)
        for key, value in response.headers.items():
            if key.lower() not in {
                'transfer-encoding', 'connection', 'content-length',
                'content-encoding', 'server', 'date',
            }:
                self.send_header(key, value)

        # requests has already decoded the response body.
        self.send_header('Content-Length', str(len(response.content)))
        self.end_headers()
        self.wfile.write(response.content)


if __name__ == '__main__':
    for port in (*SERVICES.values(), GATEWAY_PORT):
        with socket.socket() as probe:
            try:
                probe.bind((HOST, port))
            except OSError:
                raise SystemExit(
                    f'Port {port} is already in use. '
                    'Stop the previous preview or choose another environment.'
                )

    children = []
    env = os.environ.copy()
    env['INTERNAL_TOKEN'] = env.get('INTERNAL_TOKEN') or secrets.token_hex(24)

    try:
        for service, port in SERVICES.items():
            children.append(
                subprocess.Popen(
                    [sys.executable, '-m', 'app.server'],
                    env={**env, 'SERVICE': service, 'PORT': str(port)},
                )
            )

        for _ in range(40):
            if any(child.poll() is not None for child in children):
                raise RuntimeError('An application process exited during startup.')

            try:
                if all(
                    requests.get(f'http://{HOST}:{port}/health', timeout=1).status_code == 200
                    for port in SERVICES.values()
                ):
                    break
            except requests.RequestException:
                pass

            time.sleep(0.5)
        else:
            raise RuntimeError('Services did not become ready within the startup window.')

        with ThreadingHTTPServer((HOST, GATEWAY_PORT), Proxy) as gateway:
            print(f'InspectReady: http://{HOST}:{GATEWAY_PORT}', flush=True)
            gateway.serve_forever()

    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            child.wait()
