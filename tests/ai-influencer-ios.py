"""Open the real Mobile Safari app on an available iPhone simulator and collect its result."""
import json
import queue
import subprocess
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

root = Path(__file__).resolve().parents[1]
result = queue.Queue()
page = """<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
<style>*{box-sizing:border-box}body{margin:0}iframe{display:block;width:100vw;height:100dvh;border:0}</style>
<iframe id="site" src="/#ai-influencer"></iframe>
<script>
async function until(test){
  for(let i=0;i<200;i++){if(test())return;await new Promise(r=>setTimeout(r,50));}
  throw Error('Timed out waiting for '+test);
}
async function check(){
  const frame=document.getElementById('site');
  await until(()=>frame.contentDocument?.querySelectorAll('.ai-card').length===48);
  const w=frame.contentWindow,d=w.document,q=s=>d.querySelector(s);
  function assert(value,why){if(!value)throw Error(why);}
  await until(()=>d.querySelectorAll('.ai-card').length===48);
  const width=w.innerWidth;
  assert(width<=680 && d.documentElement.scrollWidth<=width,'Mobile viewport overflow: '+width);
  assert(new Set([...d.querySelectorAll('.ai-card')].map(b=>b.style.left)).size===2,'Two columns');
  w.scrollTo(0,900);
  await until(()=>w.scrollY>100);
  assert(Math.abs(q('#ai-filters').getBoundingClientRect().top)<2,'Sticky filter');
  [...d.querySelectorAll('#ai-filters button')].find(b=>b.textContent==='At Home').click();
  assert(d.querySelectorAll('.ai-card').length===8,'At Home count');
  q('.ai-card').click();
  await until(()=>q('#ai-preview').open && !q('#ai-use').disabled);
  const photo=q('#ai-scene').src, prompt=q('#ai-description').textContent;
  q('#ai-use').click();
  await until(()=>!q('#image-deck-view').hidden);
  assert(q('#deck-reference-image').src===photo && q('#deck-prompt').value.startsWith(prompt),'Deck handoff');
  assert(q('#image-deck-view button[disabled]').textContent.includes('Generate'),'Generation gate');
  q('#deck-back').click();
  await until(()=>!q('#ai-influencer-view').hidden);
  assert(d.querySelectorAll('.ai-card').length===8,'Retained category');
  return 'Passed '+width+'px '+navigator.userAgent;
}
check().then(message=>({ok:true,message})).catch(e=>({ok:false,message:String(e)}))
    .then(data=>fetch('/__result',{method:'POST',body:JSON.stringify(data)}));
</script>"""

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/__ios':
            return super().do_GET()
        payload = page.encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        if self.path != '/__result':
            return self.send_error(404)
        result.put(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send_response(204)
        self.end_headers()

def sim(*args):
    return subprocess.check_output(['xcrun', 'simctl', *args], text=True)

devices = json.loads(sim('list', 'devices', 'available', '-j'))['devices']
phones = [d for runtime, entries in devices.items() if '.iOS-' in runtime
          for d in entries if d['name'].startswith('iPhone') and d['isAvailable']]
phone = next((d for d in phones if d['state'] == 'Booted'), phones[0])
udid = phone['udid']
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    if phone['state'] != 'Booted':
        sim('boot', udid)
    sim('bootstatus', udid, '-b')
    sim('openurl', udid, f'http://127.0.0.1:{server.server_port}/__ios')
    event = result.get(timeout=130)
    print(phone['name'], event['message'], flush=True)
    assert event['ok'], event['message']
finally:
    server.shutdown()
