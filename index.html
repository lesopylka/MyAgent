from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app import app
from urllib.parse import urlsplit
client=TestClient(app)

root=Path(__file__).resolve().parents[1]
images=root/'images'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1,accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    def transport(url, data=None):
        response=client.request('GET' if data is None else 'POST',url,json=data)
        return {'ok':response.is_success,'body':response.json()}
    page.expose_function('localApi',transport)
    html=(root/'static/index.html').read_text()
    css=(root/'static/style.css').read_text()
    js=(root/'static/app.js').read_text()
    bridge="window.fetch=async (url,options)=>{const r=await window.localApi(url,options?.body?JSON.parse(options.body):null);return {ok:r.ok,json:async()=>r.body}};"
    html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+css+'</style>').replace('<script src="app.js"></script>','<script>'+bridge+js+'</script>')
    page.set_content(html)
    page.wait_for_function("document.getElementById('score').textContent==='55'")
    def shot(name):
        page.screenshot(path=str(images/(name+'.png')),animations='disabled')
    def ask(name):
        n=page.locator('.message.assistant').count()
        page.get_by_role('button',name=name,exact=True).click()
        page.wait_for_function(f"document.querySelectorAll('.message.assistant').length>{n}")
        page.locator('.traceItem').first.evaluate('(e)=>e.open=true')
    shot('01-dashboard')
    ask('Аудит');shot('02-audit')
    ask('Поиск фактов');shot('03-rag')
    ask('Вопрос жюри');shot('04-jury')
    ask('3 минуты');shot('05-timing')
    page.locator('.criterion').first.evaluate('(e)=>e.open=true')
    page.get_by_label('Пользователь и сценарий').select_option('missing')
    page.wait_for_function("document.getElementById('score').textContent==='47.5'")
    shot('06-edit')
    with page.expect_download() as info:
        page.get_by_role('button',name='Экспорт отчёта ↓').click()
    download=info.value
    download.save_as(str(root/'data/demo-export.json'))
    page.get_by_role('button',name='Сброс').click()
    page.wait_for_function("document.getElementById('score').textContent==='55'")
    page.locator('#file').set_input_files(str(root/'data/case.json'))
    page.wait_for_function("document.getElementById('file').value==='' ")
    page.set_viewport_size({'width':390,'height':844});shot('07-mobile')
    assert not errors,errors
    browser.close()
    print('Browser: 4 scenarios, status update, export, reset, import, mobile viewport; no page errors')
