"""Exercise Safari itself using a same-origin fixture on macOS and iPhone Simulator."""
import json
import queue
import subprocess
import threading
import sys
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
  const mobile=location.pathname==='/__ios';
  if(mobile)assert(/iPhone/.test(navigator.userAgent),'Expected Mobile Safari');
  else assert(navigator.userAgent.includes('Safari')&&!navigator.userAgent.includes('Chrome'),'Expected desktop Safari');
  for(const [size,columns] of (mobile?[[innerWidth,2]]:[[390,2],[820,3],[1280,4],[1680,5]])){
    frame.style.width=size+'px';
    await until(()=>new Set([...d.querySelectorAll('.ai-card')].map(b=>b.style.left)).size===columns);
    assert(d.documentElement.scrollWidth<=w.innerWidth,'Viewport overflow at '+size);
  }
  w.scrollTo(0,900);
  await until(()=>w.scrollY>100);
  assert(Math.abs(q('#ai-filters').getBoundingClientRect().top)<2,'Sticky filter');
  const ids=()=>[...d.querySelectorAll('.ai-card')].map(b=>b.dataset.template);
  const initial=ids().join(',');
  for(const [label,count] of Object.entries({'Travel':8,'At Home':8,'Intimacy':8,'Fashion':6,
                                             'Daily Life':6,'Nightlife':4,'Wellness':4,'Social':4,'All':48})){
    [...d.querySelectorAll('#ai-filters button')].find(b=>b.textContent===label).click();
    assert(d.querySelectorAll('.ai-card').length===count,label+' count');
  }
  assert(ids().join(',')===initial,'Browse order changed');
  const {templates}=await import('/ai-influencer-catalog.js');
  const input=q('#ai-character-file');
  let character;
  for(const scene of templates){
    const card=q('.ai-card[data-template="'+scene.id+'"]');
    card.scrollIntoView({block:'center'});
    await until(()=>card.querySelector('img').naturalWidth>0);
    card.click();
    await until(()=>q('#ai-preview').open && !q('#ai-use').disabled);
    if(!character){
      const encoded=atob(d.createElement('canvas').toDataURL('image/png').split(',')[1]);
      const transfer=new w.DataTransfer();
      transfer.items.add(new w.File([Uint8Array.from(encoded,c=>c.charCodeAt(0))],'my-character.png',{type:'image/png'}));
      input.files=transfer.files;input.dispatchEvent(new w.Event('change',{bubbles:true}));
    }
    q('#ai-use').click();
    await until(()=>!q('#image-deck-view').hidden);
    assert(q('#deck-reference-image').getAttribute('src')===scene.reference && q('#deck-prompt').value.startsWith(scene.prompt),'Handoff '+scene.id);
    assert(['model','mood','ratio'].every(k=>q('#deck-'+k).value===scene[k]),'Settings '+scene.id);
    assert(q('#deck-user-upload').files[0].name==='my-character.png','Lost character file');
    character=character||q('#deck-user-preview').src;
    assert(q('#deck-user-preview').src===character,'Replaced character');
    assert(q('#image-deck-view button[disabled]').textContent.includes('Generate'),'Generation gate');
    q('#deck-remove-reference').click();
    assert(!q('#deck-reference-image').hasAttribute('src') && q('#deck-user-preview').src===character,'Reference removal');
    q('#deck-back').click();
    await until(()=>!q('#ai-influencer-view').hidden);
  }
  q('.ai-card').click();q('.ai-close').click();
  await until(()=>!q('#ai-preview').open && d.activeElement.matches('.ai-card'));
  return 'Passed 48 handoffs in '+(mobile?'Mobile Safari':'desktop Safari')+' '+navigator.userAgent;

}
check().then(message=>({ok:true,message})).catch(e=>({ok:false,message:String(e)}))
    .then(data=>fetch('/__result',{method:'POST',body:JSON.stringify(data)}));
</script>"""

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ('/__ios', '/__mac'):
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

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    base = f'http://127.0.0.1:{server.server_port}'
    if sys.argv[1] == 'ios':
        devices = json.loads(sim('list', 'devices', 'available', '-j'))['devices']
        phones = [d for runtime, entries in devices.items() if '.iOS-' in runtime
                  for d in entries if d['name'].startswith('iPhone') and d['isAvailable']]
        phone = next((d for d in phones if d['state'] == 'Booted'), phones[0])
        udid = phone['udid']
        print('Booting', phone['name'], flush=True)
        if phone['state'] != 'Booted':
            sim('boot', udid)
        sim('bootstatus', udid, '-b')
        sim('openurl', udid, base + '/__ios')
    else:
        subprocess.run(['open', '-a', 'Safari', base + '/__mac'], check=True)
    event = result.get(timeout=150)
    print(event['message'], flush=True)
    assert event['ok'], event['message']
finally:
    server.shutdown()
