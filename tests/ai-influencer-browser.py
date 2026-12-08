"""Run in Chrome or macOS Safari via Selenium 4 against a static SynthKiss checkout."""
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait

root = Path(__file__).resolve().parents[1]
class Fixture(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/__viewport':
            return super().do_GET()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(b'<!doctype html><title>SynthKiss responsive test</title><body></body>')

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Fixture, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}'
browser = sys.argv[1]
if browser == 'safari':
    driver = webdriver.Safari()
elif browser in ('chrome', 'chrome-mobile'):
    options = webdriver.ChromeOptions()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    if browser == 'chrome-mobile':
        options.add_experimental_option('mobileEmulation', {
            'deviceMetrics': {'width': 390, 'height': 844, 'pixelRatio': 3, 'touch': True, 'mobile': True},
            'clientHints': {'platform': 'Android', 'mobile': True}
        })
    driver = webdriver.Chrome(options=options)
else:
    raise ValueError(browser)

expected = {'All': 48, 'Travel': 8, 'At Home': 8, 'Intimacy': 8, 'Fashion': 6,
            'Daily Life': 6, 'Nightlife': 4, 'Wellness': 4, 'Social': 4}
js = driver.execute_script
wait = WebDriverWait(driver, 15)
def ready(script):
    return wait.until(lambda _: js('return ' + script))
def press(selector):
    js('document.querySelector(arguments[0]).click()', selector)

try:
    # Iframes allow an exact responsive viewport even below Safari's minimum window size.
    driver.get(url + '/__viewport')
    js("document.body.innerHTML='<iframe title=\"Studio\"></iframe>';"
       "Object.assign(document.body.style,{margin:0});"
       "Object.assign(document.querySelector('iframe').style,{height:'820px',border:'0'});")
    # Home composer: exact approved desktop and mobile geometry, local preparation only.
    for width in ([390] if browser == 'chrome-mobile' else [390, 1280]):
        frame = driver.find_element('tag name', 'iframe')
        js("arguments[0].style.width=arguments[1]+'px';arguments[0].src=arguments[2]",
           frame, width, url + '/?home-test=' + str(width))
        driver.switch_to.frame(frame)
        ready("!!document.querySelector('.enter')")
        assert js("return document.querySelector('.enter').hash") == '#home'
        press('.enter')
        ready("document.body.classList.contains('view-home')")
        assert js("return document.querySelector('#home-title').textContent") == 'What do you want to create?'
        assert js("return document.documentElement.scrollWidth <= window.innerWidth")
        assert js("return document.querySelector('.home-composer').getBoundingClientRect().width <= 710")
        assert js("return document.querySelector('#home-poster video') === document.querySelector('#template-card-video')")
        js("""window.homeUnexpectedWrites=0;
             const originalFetch=window.fetch, originalOpen=XMLHttpRequest.prototype.open;
             window.fetch=function(url, options){if((options?.method||'GET').toUpperCase()!=='GET')window.homeUnexpectedWrites++;return originalFetch.apply(this,arguments)};
             XMLHttpRequest.prototype.open=function(method){if(method.toUpperCase()!=='GET')window.homeUnexpectedWrites++;return originalOpen.apply(this,arguments)};
             """)
        press('.home-send')
        assert js("return location.hash") == '#home'
        assert js("return document.querySelector('#home-status').textContent.includes('Add an idea')")
        press('[data-home-mode="image"]')
        assert js("return document.querySelector('#home-mode').value") == 'image'
        js("""const input=document.querySelector('#home-file'), transfer=new DataTransfer();
              const canvas=document.createElement('canvas'), bytes=atob(canvas.toDataURL('image/png').split(',')[1]);
              transfer.items.add(new File([Uint8Array.from(bytes,c=>c.charCodeAt(0))],'local-reference.png',{type:'image/png'}));
              input.files=transfer.files;input.dispatchEvent(new Event('change',{bubbles:true}));
              document.querySelector('#home-direction').value='Soft studio lighting';""")
        assert js("return document.querySelector('#home-file-image').src.startsWith('blob:')")
        press('.home-send')
        ready("location.hash==='#image' && !document.querySelector('#image-deck-view').hidden")
        assert js("return document.querySelector('#deck-prompt').value") == 'Soft studio lighting'
        assert js("return document.querySelector('#deck-reference-image').src.startsWith('blob:')")
        assert js("return document.querySelector('#deck-user-upload').files.length") == 0
        assert js("return document.querySelector('#image-deck-view button[disabled]').textContent.includes('Generate')")
        press('#deck-back')
        ready("location.hash==='#home' && document.body.classList.contains('view-home')")
        assert js("return !document.querySelector('#home-attachment').hidden")
        press('[data-home-mode="image-to-video"]')
        press('.home-send')
        ready("location.hash==='#image-to-video' && !document.querySelector('#home-video-draft').hidden")
        assert js("return document.querySelector('#home-draft-direction').value") == 'Soft studio lighting'
        assert js("return document.querySelector('#home-draft-file').textContent.includes('local-reference.png')")
        assert js("return document.querySelectorAll('#template-tool-view .template-showcase').length") == 3
        assert js("return document.querySelector('#template-card-open video') === document.querySelector('#template-card-video')")
        press('#home-draft-back')
        ready("document.body.classList.contains('view-home')")
        press('#home-remove')
        assert js("return document.querySelector('#home-attachment').hidden")
        press('[data-home-mode="text-to-image"]')
        press('.home-send')
        ready("location.hash==='#image' && !document.querySelector('#image-deck-view').hidden")
        assert js("return document.querySelector('#deck-reference-image').hidden")
        press('#deck-back')
        ready("document.body.classList.contains('view-home')")
        for number, title in [('001','Shoreline'),('002','Altitude'),('003','Champagne Overload')]:
            press('[data-home-film="'+number+'"]')
            ready("document.querySelector('#template-dialog').open")
            assert js("return document.querySelector('#template-dialog-title').textContent") == title
            press('#template-dialog-close')
            ready("!document.querySelector('#template-dialog').open")
        assert js("return window.homeUnexpectedWrites") == 0
        if width == 390:
            press('.menu-toggle')
            ready("document.querySelector('.menu-toggle').getAttribute('aria-expanded')==='true'")
            press('.nav-link[href="#inspiration"]')
            ready("!document.querySelector('#inspiration-view').hidden")
        print(f'{browser} {width}px / Home deck, local references, video preparation and three films passed', flush=True)
        driver.switch_to.default_content()
    first = tail = None
    sizes = [(390, 2)] if browser == 'chrome-mobile' else [(390, 2), (820, 3), (1280, 4), (1680, 5)]
    for width, columns in sizes:
        frame = driver.find_element('tag name', 'iframe')
        js("arguments[0].style.width=arguments[1]+'px';arguments[0].src=arguments[2]",
           frame, width, url + '/?viewport=' + str(width) + '#ai-influencer')
        driver.switch_to.frame(frame)
        ready("document.querySelectorAll('.ai-card').length===48")
        assert js("return document.querySelector('#ai-title').textContent") == 'AI Influencer'
        assert js("return document.documentElement.scrollWidth <= window.innerWidth")
        assert js("return new Set([...document.querySelectorAll('.ai-card')].map(b=>b.style.left)).size") == columns
        assert js("return document.querySelector('[href=\"#inspiration\"]').nextElementSibling.hash") == '#ai-influencer'
        ids = js("return [...document.querySelectorAll('.ai-card')].map(b=>b.dataset.template)")
        assert len(set(ids)) == 48
        if first:
            assert ids[:12] == first and ids[12:] != tail
        first, tail = ids[:12], ids[12:]
        js("window.scrollTo(0,800)")
        ready("window.scrollY>100")
        assert abs(js("return document.querySelector('#ai-filters').getBoundingClientRect().top")) < 2
        for label, count in expected.items():
            js("[...document.querySelectorAll('#ai-filters button')].find(b=>b.textContent===arguments[0]).click()", label)
            assert js("return document.querySelectorAll('.ai-card').length") == count
            assert js("return document.querySelector('#ai-filters [aria-pressed=true]').textContent") == label
        press('#ai-filters button')
        assert js("return [...document.querySelectorAll('.ai-card')].map(b=>b.dataset.template)") == ids
        press('.ai-card')
        ready("document.querySelector('#ai-preview').open && !document.querySelector('#ai-use').disabled")
        # A local test file exercises the normal change handler and reference separation.
        js("""const canvas=document.createElement('canvas'), input=document.querySelector('#ai-character-file');
              const encoded=atob(canvas.toDataURL('image/png').split(',')[1]);
              const transfer=new DataTransfer();
              transfer.items.add(new File([Uint8Array.from(encoded,c=>c.charCodeAt(0))],'character.png',{type:'image/png'}));
              input.files=transfer.files;input.dispatchEvent(new Event('change',{bubbles:true}));""")
        scene = js("return document.querySelector('#ai-scene').src")
        prompt = js("return document.querySelector('#ai-description').textContent")
        press('#ai-use')
        ready("location.hash==='#image' && !document.querySelector('#image-deck-view').hidden")
        assert js("return document.querySelector('#deck-reference-image').src") == scene
        assert js("return document.querySelector('#deck-prompt').value.startsWith(arguments[0])", prompt)
        assert js("return /body proportions/.test(document.querySelector('#deck-prompt').value)")
        assert js("return document.querySelector('#deck-user-upload').files[0].name") == 'character.png'
        photo = js("return document.querySelector('#deck-user-preview').src")
        assert photo.startswith('blob:') and js("return document.querySelector('#image-deck-view button[disabled]').textContent.includes('Generate')")
        press('#deck-back')
        ready("location.hash==='#ai-influencer' && !document.querySelector('#ai-influencer-view').hidden")
        press('.ai-card:nth-child(2)')
        ready("!document.querySelector('#ai-use').disabled")
        press('#ai-use')
        ready("location.hash==='#image' && !document.querySelector('#image-deck-view').hidden")
        assert js("return document.querySelector('#deck-user-preview').src") == photo
        assert js("return document.querySelector('#deck-user-upload').files[0].name") == 'character.png'
        press('#deck-remove-reference')
        assert js("return !document.querySelector('#deck-reference-image').hasAttribute('src')")
        assert js("return document.querySelector('#deck-user-preview').src") == photo
        press('#deck-back')
        ready("!document.querySelector('#ai-influencer-view').hidden")
        press('.ai-card')
        press('.ai-close')
        ready("!document.querySelector('#ai-preview').open")
        ready("document.activeElement.matches('.ai-card')")
        if browser == 'chrome-mobile':
            assert js("return navigator.maxTouchPoints>0")
        if width == 390:
            press('.menu-toggle')
            ready("document.querySelector('.menu-toggle').getAttribute('aria-expanded')==='true'")
            press('.nav-link[href=\"#inspiration\"]')
            ready("!document.querySelector('#inspiration-view').hidden")
            press('.menu-toggle')
            press('.nav-link[href="#ai-influencer"]')
            ready("!document.querySelector('#ai-influencer-view').hidden")
        print(f'{browser} {width}px / {columns} columns passed', flush=True)
        driver.switch_to.default_content()
    # Check every preview and original actually decodes. Match metadata and real deck options.
    driver.switch_to.frame(driver.find_element('tag name', 'iframe'))
    driver.set_script_timeout(120)
    errors = driver.execute_async_script("""
      const done=arguments[0];
      (async()=>{
        const {templates}=await import('/ai-influencer-catalog.js');
        const errors=[];
        const seen=new Set();
        const q=s=>document.querySelector(s);
        const until=async(test)=>{
          for(let t=0;t<100;t++){if(test())return;await new Promise(r=>setTimeout(r,20));}
          throw Error('Timed out: '+test);
        };
        let writes=0;
        const fetchResource=window.fetch;
        window.fetch=(url,options)=>{
          if((options?.method||'GET').toUpperCase()!=='GET')writes++;
          return fetchResource(url,options);
        };
        for(const t of templates){
          if(!t.prompt || t.prompt.length+120>500 || seen.has(t.reference))errors.push(t.id+': metadata');
          seen.add(t.reference);
          for(const k of ['model','mood','ratio'])
            if(![...document.getElementById('deck-'+k).options].some(o=>o.value===t[k]))errors.push(t.id+': '+k);
          for(const k of ['reference','preview']){
            const im=new Image(); im.src=t[k]; await im.decode();
            if(k==='reference' && Math.max(im.naturalHeight,im.naturalWidth)<1000)errors.push(t.id+': resolution');
            if(k==='preview' && Math.abs(im.naturalWidth/im.naturalHeight-t.width/t.height)>.02)errors.push(t.id+': geometry');
          }
          q('.ai-card[data-template="'+t.id+'"]').click();
          await until(()=>q('#ai-preview').open && !q('#ai-use').disabled);
          q('#ai-use').click();
          await until(()=>!q('#image-deck-view').hidden);
          if(q('#deck-reference-image').getAttribute('src')!==t.reference ||
            !q('#deck-prompt').value.startsWith(t.prompt) ||
            ['model','mood','ratio'].some(k=>q('#deck-'+k).value!==t[k]))errors.push(t.id+': handoff');
          q('#deck-back').click();
          await until(()=>!q('#ai-influencer-view').hidden);
        }
        if(writes)errors.push('Unexpected request during preparation');
        return errors;
      })().then(done,e=>done([String(e)]));
    """)
    assert not errors, errors
    print('All 48 previews, originals, prompt budgets, settings and individual deck handoffs passed.')
finally:
    driver.quit()
    server.shutdown()
