"""Run from the repo root after building frontend/dist. No real API or journal needed."""
import http.server
import pathlib
import subprocess
import tempfile
import threading

dist = pathlib.Path('frontend/dist')
harness = """
<script>
let rejectNext = false
window.fetch = async (url, options) => {
  if (options.headers['X-API-Key'] !== 'synthetic' || rejectNext)
    return new Response('', {status:401})
  if(url === '/api/session') return Response.json({authenticated:true})
  if(['/api/search','/api/semantic_search','/api/insights'].includes(url) && (options.method !== 'POST' || !options.body)) throw Error('missing POST body')
  if(url === '/api/insights') return Response.json({answer:'mock-answer', sources:[]})
  return Response.json([{id:1,date:'2026-01-01',raw_text:'mock-'+url.split('?')[0].split('/').pop()}])
}
onload = async () => {
  const pause = () => new Promise(resolve=>setTimeout(resolve,100))
  const check = value => {if(!document.body.innerText.includes(value)) throw Error(value)}
  const button = value => [...document.querySelectorAll('button')].find(b=>b.innerText.trim()===value).click()
  async function enter(value) {
    const input = document.querySelector('input')
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,value)
    input.dispatchEvent(new Event('input',{bubbles:true}))
    await pause()
    if(input.type==='password') button('Unlock')
    else input.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter', bubbles:true}))
    await pause()
  }
  try {
    await pause()
    await enter('synthetic'); check('mock-entries')
    await enter('forest'); check('mock-search')
    button('Semantic'); await pause(); check('mock-semantic_search')
    button('Lock'); await pause(); check('Unlock')
    await enter('wrong'); check('Could not unlock')
    if(document.body.innerText.includes('mock-') || sessionStorage.getItem('reverie_key')) throw Error('stale')
    await enter('synthetic'); check('mock-entries')
    button('Insights'); await pause(); await enter('forest'); check('mock-answer')
    rejectNext=true; await enter('expired'); check('Unlock')
    if(sessionStorage.getItem('reverie_key')) throw Error('401')
    document.title='PASS'
  } catch(e) {document.title='FAIL '+e.message}
}
</script>
"""
class Mock(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            body = (dist/'index.html').read_text().replace('<head>', '<head>'+harness).encode()
            mime = 'text/html'
        elif self.path in assets:
            body = assets[self.path].read_bytes()
            mime = 'text/javascript' if self.path.endswith('.js') else 'text/css'
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass

assets = {'/assets/'+p.name:p for p in (dist/'assets').iterdir() if p.suffix in ('.js','.css')}
with http.server.ThreadingHTTPServer(('127.0.0.1',0),Mock) as server, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    result = subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless','--disable-background-networking','--no-first-run','--user-data-dir='+profile,'--virtual-time-budget=5000','--dump-dom',f'http://127.0.0.1:{server.server_port}/'],capture_output=True,timeout=35)
    server.shutdown()
    assert b'<title>PASS</title>' in result.stdout, result.stdout.split(b'<title>')[-1][:100]
    print('PASS: entries, keyword, semantic, lock during search, wrong key, insights, 401')
