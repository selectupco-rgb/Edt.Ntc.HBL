from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import urllib.request, urllib.parse, urllib.error, json, os

class Handler(SimpleHTTPRequestHandler):
    def send_head(self):
        # Never answer 304 for the editor: clients should receive the latest file.
        if 'If-Modified-Since' in self.headers: del self.headers['If-Modified-Since']
        if 'If-None-Match' in self.headers: del self.headers['If-None-Match']
        return super().send_head()
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()
    def do_POST(self):
        if self.path != '/api/revisar-texto':
            self.send_error(404); return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size < 1 or size > 100000: raise ValueError('O texto é muito grande.')
            payload = json.loads(self.rfile.read(size))
            text = payload.get('text', '')
            if not isinstance(text, str) or not text.strip() or len(text) > 20000:
                raise ValueError('Insira um texto de até 20 mil caracteres.')
            data = urllib.parse.urlencode({'language':'pt-BR', 'text':text}).encode()
            req = urllib.request.Request('https://api.languagetool.org/v2/check', data=data, headers={'User-Agent':'HabblerNewsStudio/1.0'}, method='POST')
            with urllib.request.urlopen(req, timeout=25) as response:
                result = json.loads(response.read())
            result = {'matches':result.get('matches', []), 'warnings':result.get('warnings', {})}
            self.respond(200, result)
        except ValueError as e: self.respond(400, {'error':str(e)})
        except (urllib.error.URLError, TimeoutError, OSError): self.respond(502, {'error':'Não foi possível consultar o serviço de revisão. Tente novamente mais tarde.'})
        except Exception: self.respond(500, {'error':'Não foi possível revisar o texto agora.'})
    def respond(self, code, payload):
        data=json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)

if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT', '3000'))), Handler).serve_forever()
