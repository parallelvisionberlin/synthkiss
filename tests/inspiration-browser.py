"""Browser regression coverage for the scoped Inspiration gallery."""
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait

root = Path(__file__).resolve().parents[1]
server = ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
options = webdriver.ChromeOptions()
options.add_argument('--headless=new')
options.add_argument('--no-sandbox')
driver=webdriver.Chrome(options=options)
js=driver.execute_script
wait=WebDriverWait(driver,15)
def ready(script):
    return wait.until(lambda _:js('return '+script))
def click(selector):
    driver.find_element('css selector',selector).click()
try:
    for width, columns in [(1600,6),(1100,4),(390,2)]:
        driver.set_window_size(1700,1000)
        driver.get(f'http://127.0.0.1:{server.server_port}/index.html')
        js("document.body.innerHTML='<iframe title=\"Studio\"></iframe>';document.body.style.margin='0';")
        frame=driver.find_element('tag name','iframe')
        js("Object.assign(arguments[0].style,{width:arguments[1]+'px',height:'900px',border:'0'});arguments[0].src=arguments[2]",frame,width,f'http://127.0.0.1:{server.server_port}/studio.html#inspiration')
        driver.switch_to.frame(frame)
        assert js("return window.innerWidth")==width
        ready("document.querySelectorAll('#inspiration-grid .inspire-card').length===12")
        assert not js("return document.querySelector('#inspiration-preview').open")
        assert js("return document.documentElement.scrollWidth <= window.innerWidth")
        assert int(js("return getComputedStyle(document.querySelector('#inspiration-grid')).columnCount"))==columns
        assert js("return document.querySelectorAll('#inspiration-grid img').length") == 12
        assert js("return new Set([...document.querySelectorAll('#inspiration-grid button')].map(b=>b.dataset.id)).size") == 12
        js("[...document.querySelectorAll('#inspiration-filters button')].find(b=>b.textContent==='Night').click()")
        assert js("return document.querySelectorAll('#inspiration-grid button').length")==2
        js("document.querySelector('#inspiration-search').value='Midnight';document.querySelector('#inspiration-search').dispatchEvent(new Event('input'))")
        assert js("return document.querySelectorAll('#inspiration-grid button').length")==1
        click('[data-id="midnight-heat"]')
        ready("document.querySelector('#inspiration-preview').open")
        assert js("return document.querySelectorAll('#inspire-reference-options button').length")==3
        click('#inspire-reference-options button:nth-child(2)')
        ref=js("return document.querySelector('#inspire-reference-options [aria-pressed=true]').dataset.url")
        prompt=js("return document.querySelector('#inspire-prompt').value")
        click('#inspire-use')
        ready("location.hash==='#image'&&!document.querySelector('#image-deck-view').hidden")
        assert js("return document.querySelector('#deck-reference-image').getAttribute('src')")==ref
        assert js("return document.querySelector('#deck-prompt').value")==prompt
        assert js("return document.querySelector('#image-deck-view button[disabled]').textContent.includes('Generate')")
        click('#deck-back')
        ready("location.hash==='#inspiration'&&!document.querySelector('#inspiration-view').hidden")
        assert js("return document.querySelector('#inspiration-search').value")=='Midnight'
        assert not js("return document.querySelector('#inspiration-preview').open")
        js("document.querySelector('#inspiration-search').value='';document.querySelector('#inspiration-search').dispatchEvent(new Event('input'));document.querySelector('#inspiration-filters button').click()")
        click('[data-id="paris-by-night"]')
        ready("document.querySelector('#inspiration-preview').open")
        assert js("return document.querySelector('#inspire-ratio').value")=='3:4'
        click('#inspire-use')
        ready("location.hash==='#image'")
        assert js("return document.querySelector('#deck-ratio').value")=='3:4'
        assert js("return document.querySelector('#deck-reference-image').getAttribute('src')")=='assets/scenes/paris-by-night.webp'
        click('#deck-back')
        ready("location.hash==='#inspiration'")
        js("document.querySelector('#inspiration-search').value='no-match';document.querySelector('#inspiration-search').dispatchEvent(new Event('input'))")
        assert not js("return document.querySelector('#inspiration-empty').hidden")
        print(f'{width}px: gallery, filters, search, dialog, references and handoff passed',flush=True)
        driver.switch_to.default_content()
finally:
    driver.quit()
    server.shutdown()
