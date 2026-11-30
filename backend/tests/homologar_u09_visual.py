"""U09 visual: usa o PharmaFind já iniciado pela U08 em 8080/5501.
Somente consultas HTTP; não recebe credenciais nem executa SQL/build/stop.
Navegador e perfil são próprios. Estados de falha/ausência usam stubs identificados.
Uso: python -u backend/tests/homologar_u09_visual.py
"""
from pathlib import Path
import sys,json,hashlib,urllib.request,time,base64,subprocess
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend/tests'))
from homologar_u06 import BrowserQA
PHASE='depois'
OUT=ROOT/'docs/evidencias/u09/refinamento'/PHASE;OUT.mkdir(parents=True,exist_ok=True)
report={'fase':PHASE,'httpPort':8080,'existingServersPreserved':True,'launcherReused':True,'checks':[]}
browser=None
def snapshot():
 d={}
 for med in range(1001,1007):
  req=urllib.request.Request(f'http://127.0.0.1:8080/api/v1/medicamentos/{med}/comparacao',data=b'{"ordenacao":"preco","localizacao":null}',headers={'Content-Type':'application/json'})
  result=json.load(urllib.request.urlopen(req,timeout=10));d[str(med)]=result
  for offer in result['ofertasDisponiveis']+result['ofertasIndisponiveis']:
   path=f"{med}/historico?farmaciaId={offer['farmaciaId']}"
   d[path]=json.load(urllib.request.urlopen('http://127.0.0.1:8080/api/v1/medicamentos/'+path,timeout=10))
 return d
def shot(name,selector=None,preservar=False):
 if not preservar:browser.js("document.activeElement?.blur();window.scrollTo({top:0,left:0,behavior:'instant'})")
 time.sleep(.05)
 if selector:
  rect=browser.js('(()=>{const r=document.querySelector('+json.dumps(selector)+').getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height,scale:1}})()')
 else:rect=browser.js('({x:0,y:0,width:innerWidth,height:document.documentElement.scrollHeight,scale:1})')
 d=browser.command('Page.captureScreenshot',{'captureBeyondViewport':True,'clip':rect});(OUT/(name+'.png')).write_bytes(base64.b64decode(d['data']))
try:
 initial=snapshot();report['responseHash']=hashlib.sha256(json.dumps(initial,sort_keys=True).encode()).hexdigest()
 browser=BrowserQA(ROOT,OUT,report,frontend_url='http://127.0.0.1:5501/')
 for width in (320,390,768,1280,1920):
  browser.size(width);browser.goto('index.html');time.sleep(.2)
  if width in (390,1280):shot('inicial-'+str(width))
  browser.goto('consulta.html?termo=Dipi');browser.wait("document.querySelectorAll('.offer-button').length===2")
  if width in (390,1280):shot('catalogo-'+str(width))
  browser.check('catálogo sem overflow '+str(width),'document.documentElement.scrollWidth<=innerWidth')
  browser.select(0,keyboard=True);shot('ofertas-fechadas-'+str(width))
  browser.check('ofertas fechadas sem overflow '+str(width),'document.documentElement.scrollWidth<=innerWidth')
  browser.check('aviso institucional único '+str(width),"document.querySelectorAll('#academicNotice').length===1 && comparisonPanel.contains(document.getElementById('academicNotice')) && !document.querySelector('.api-notices').textContent.includes('Ofertas demonstrativas:')")
  browser.check('histórico sob demanda '+str(width),"document.querySelectorAll('.history-panel canvas').length===0 && performance.getEntriesByType('resource').filter(r=>r.name.includes('/historico?')).length===0")
  browser.js("document.querySelector('.history-toggle').focus()")
  browser.key('Enter');browser.wait("document.querySelector('.history-panel canvas')!==null")
  browser.check('teclado e aria-expanded '+str(width),"document.activeElement.matches('.history-toggle') && document.activeElement.getAttribute('aria-expanded')==='true'")
  browser.check('duas séries lineares sem lacunas conectadas '+str(width),"(()=>{const c=Object.values(Chart.instances)[0];return c.data.datasets.length===2 && c.data.datasets.every(d=>d.tension===0 && d.spanGaps===false) && c.options.plugins.legend.display===false && document.querySelectorAll('.history-legend li').length===4})()")
  expected=initial['1002/historico?farmaciaId=2001']
  browser.check('preços e médias preservados '+str(width),"JSON.stringify(Object.values(Chart.instances)[0].data.datasets.map(d=>d.data))===JSON.stringify("+json.dumps([[m['preco'] for m in expected['meses']],[m['media'] for m in expected['meses']]])+")")
  browser.check('indicadores em grade legível '+str(width),"document.querySelectorAll('.history-indicator').length===4 && parseFloat(getComputedStyle(document.querySelector('.history-indicator-value')).fontSize)>parseFloat(getComputedStyle(document.querySelector('.history-indicator h4')).fontSize)")
  browser.js("document.querySelector('.history-table').open=true");time.sleep(.25)
  browser.check('sem overflow '+str(width),'document.documentElement.scrollWidth<=innerWidth')
  shot('historico-'+str(width),'.offer-history')
  browser.check('tabela semântica e amostra explícita '+str(width),"document.querySelectorAll('.history-table tbody tr').length===6 && document.querySelectorAll('.history-position').length===6 && document.querySelector('.history-sample').textContent==='2 farmácias'")
  if width<700:
   browser.check('rolagem confinada à tabela '+str(width),"(()=>{const r=document.querySelector('.history-table-scroll');return r.scrollWidth>r.clientWidth && getComputedStyle(r).overflowX==='auto' && document.documentElement.scrollWidth<=innerWidth})()")
   browser.js("document.querySelector('.history-table-scroll').focus()");browser.command('Input.dispatchKeyEvent',{'type':'keyDown','key':'ArrowRight','code':'ArrowRight','windowsVirtualKeyCode':39});browser.command('Input.dispatchKeyEvent',{'type':'keyUp','key':'ArrowRight','code':'ArrowRight','windowsVirtualKeyCode':39});time.sleep(.15)
   browser.check('tabela acessível por teclado '+str(width),"document.querySelector('.history-table-scroll').scrollLeft>0 && scrollX===0")
  if width in (390,1280):shot('ofertas-expandidas-'+str(width))
  browser.js("document.querySelectorAll('.history-toggle')[1].click()")
  browser.wait("Object.values(Chart.instances).length===2")
  browser.check('históricos independentes '+str(width),"document.querySelectorAll('.history-toggle[aria-expanded=true]').length===2 && Object.values(Chart.instances).length===2")
  browser.check('alta e queda com semântica distinta '+str(width),"document.querySelector('.history-queda')!==null && document.querySelector('.history-alta')!==null && getComputedStyle(document.querySelector('.history-queda .history-indicator-value')).color!==getComputedStyle(document.querySelector('.history-alta .history-indicator-value')).color")
  if width==1280:shot('dois-historicos')
  browser.js("document.querySelectorAll('.history-toggle')[1].click();document.querySelector('.history-toggle').click();document.querySelector('.history-toggle').click()")
  browser.wait("Object.values(Chart.instances).length===1")
  browser.check('reabertura reutiliza cache '+str(width),"performance.getEntriesByType('resource').filter(r=>r.name.includes('/historico?')).length===2")
 # Contraste de textos em superfícies efetivamente renderizadas (WCAG sRGB).
 pares=[('.history-queda .history-indicator-value','.history-queda'),('.history-alta .history-indicator-value','.history-alta'),('.history-minimum .history-indicator-value','.history-minimum'),('.history-position-abaixo','.history-position-abaixo'),('.history-position-acima','.history-position-acima'),('.history-table thead th','.history-table thead th'),('.history-legend li','.history-chart-panel'),('.history-demo-badge','.history-demo-badge'),('#academicNotice p','#academicNotice')]
 report['contrast']=[]
 for texto,fundo in pares:
  cores=browser.js('['+json.dumps(texto)+','+json.dumps(fundo)+'].map((s,i)=>getComputedStyle(document.querySelector(s))[i===0?"color":"backgroundColor"])')
  import re
  def luminancia(c):
   values=[int(v)/255 for v in re.findall(r"[0-9]+",c)[:3]]
   linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
   return sum(v*peso for v,peso in zip(linear,(.2126,.7152,.0722)))
  a,b=sorted([luminancia(c) for c in cores]);razao=(b+.05)/(a+.05)
  report['contrast'].append({'text':texto,'colors':cores,'ratio':round(razao,2)})
  browser.check('contraste mínimo 4.5:1 '+texto,str(razao)+'>=4.5')
 browser.size(1280)
 browser.js("document.querySelector('.history-chart canvas').scrollIntoView({block:'center',behavior:'instant'})")
 coords=browser.js("(()=>{const c=Object.values(Chart.instances)[0],p=c.getDatasetMeta(0).data[5],r=c.canvas.getBoundingClientRect();return {x:r.left+p.x,y:r.top+p.y}})()")
 browser.command('Input.dispatchMouseEvent',{'type':'mouseMoved',**coords})
 browser.wait("!document.querySelector('.history-tooltip').hidden")
 browser.check('tooltip real com campos separados e semântica',"document.querySelectorAll('.history-tooltip dl>div').length===4 && document.querySelector('.history-tooltip').textContent.includes('2 farmácias na amostra') && document.querySelector('.history-tooltip .history-text-abaixo')!==null")
 shot('tooltip-1280','.history-chart',preservar=True)
 browser.js("document.querySelector('.comparison-header button').click()")
 browser.check('voltar preserva aviso e destrói gráficos',"document.querySelectorAll('#academicNotice').length===1 && !comparisonPanel.contains(document.getElementById('academicNotice')) && Object.values(Chart.instances).length===0")
 browser.select(0)
 browser.js("document.getElementById('cepOpen').click();document.getElementById('cepInput').value='72429-005';document.getElementById('saveCep').click()")
 browser.wait("comparisonPanel.getAttribute('aria-busy')==='false'")
 browser.check('CEP e distância preservados',"window.pharmafindLocalizacao.origem==='cep' && comparisonPanel.textContent.includes('linha reta')")
 browser.js("document.getElementById('removeLocation').click()")
 browser.wait("comparisonPanel.getAttribute('aria-busy')==='false'")
 browser.check('remoção de localização preservada',"window.pharmafindLocalizacao===null && document.querySelectorAll('#academicNotice').length===1")
 browser.size(390)
 browser.js("window.qaRealFetch=fetch;window.fetch=(...a)=>String(a[0]).includes('/historico?')?new Promise((resolve,reject)=>{window.qaResolve=resolve;window.qaReject=reject}):qaRealFetch(...a);document.querySelector('.history-toggle').click()")
 browser.wait("document.querySelector('.history-loading')!==null")
 shot('carregamento-390','.offer-history')
 browser.command('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
 browser.check('movimento reduzido respeitado',"getComputedStyle(document.querySelector('.history-loading-dot')).animationName==='none' && getComputedStyle(document.querySelector('.history-toggle')).transitionDuration==='0s'")
 browser.js("qaReject(new Error('Falha controlada exclusivamente no teste'))")
 browser.wait("document.querySelector('.history-error')!==null")
 shot('erro-390','.offer-history')
 browser.check('erro acessível e nova tentativa',"document.querySelector('.history-error [role=alert]')!==null && document.querySelector('.history-error button').textContent==='Tentar novamente'")
 browser.js("window.fetch=qaRealFetch;document.querySelector('.history-error button').click()")
 browser.wait("document.querySelector('.history-panel canvas')!==null")
 browser.check('recuperação real após falha controlada',"Object.values(Chart.instances).length===1")
 browser.command('Emulation.setEmulatedMedia',{'features':[]})
 # Ausência/insuficiência são fixtures de resposta, sem gravação no banco existente.
 original=initial['1002/historico?farmaciaId=2001']
 for status in ('vazio','insuficiente','virada-ano'):
  fixture=json.loads(json.dumps(original));fixture['status']='disponivel' if status=='virada-ano' else status
  if status=='virada-ano':
   for m,mes in zip(fixture['meses'],('2026-08','2026-09','2026-10','2026-11','2026-12','2027-01')):m['mes']=mes
   fixture['meses'][-1]['parcial']=True
  for i,m in enumerate(fixture['meses']):
   if status=='vazio' or (status=='insuficiente' and i!=5):
    m.update(preco=None,diferencaMonetaria=None,diferencaPercentual=None,classificacao='indisponivel')
   if status=='vazio':m.update(media=None,quantidadeFarmacias=0)
  fixture['indicadores'].update(ultimoMes=None,periodo=None,menorPreco=None if status=='vazio' else original['indicadores']['menorPreco'],diferencaMedia=fixture['meses'][-1])
  browser.js("window.fetch=qaRealFetch;consultarComparacao(medicamentoSelecionado)")
  browser.wait("comparisonPanel.getAttribute('aria-busy')==='false'")
  browser.js("window.qaFixture="+json.dumps(fixture)+";window.fetch=(...a)=>String(a[0]).includes('/historico?')?Promise.resolve(new Response(JSON.stringify(qaFixture),{headers:{'Content-Type':'application/json'}})):qaRealFetch(...a);document.querySelector('.history-toggle').click()")
  if status=='virada-ano':
   browser.wait("document.querySelector('.history-panel canvas')!==null")
   browser.check('virada de ano legível em 390 com mês parcial',"(()=>{const c=Object.values(Chart.instances)[0];return Array.isArray(c.data.labels[0]) && c.data.labels[0][1]==='2026' && c.data.labels[5][1]==='2027' && document.querySelector('.history-period').textContent.includes('parcial') && document.documentElement.scrollWidth<=innerWidth})()")
   shot(status+'-390','.offer-history')
   continue
  browser.wait("document.querySelector('.history-notice')!==null")
  browser.check('estado controlado '+status,"document.querySelector('.history-notice').textContent.includes("+json.dumps('não possui histórico' if status=='vazio' else 'apenas um mês')+")")
  shot(status+'-390','.offer-history')
 browser.js("window.fetch=qaRealFetch;document.querySelector('.comparison-header button').click()")
 for termo,med in [('Paracetamol',1003),('Loratadina',1005),('Ibuprofeno',1004)]:
  browser.search(termo);browser.wait("document.querySelectorAll('.offer-button').length===1");browser.select(0)
  browser.check('ofertas e disponibilidade preservadas '+termo,"document.querySelectorAll('.offers-list > .offer-card').length==="+str(len(initial[str(med)]['ofertasDisponiveis'])+len(initial[str(med)]['ofertasIndisponiveis'])))
  browser.check('imagens dinâmicas preservadas '+termo,"document.querySelector('.comparison-medicine-image').complete && document.querySelector('.comparison-medicine-image').naturalWidth>0 && document.querySelector('.comparison-medicine-image').getAttribute('src').startsWith('assets/medicamentos/')")
  if med==1003:browser.check('resumo sem preços calculáveis usa tom neutro',"document.querySelectorAll('.summary-neutral').length===2 && comparisonPanel.textContent.includes('Nenhuma oferta disponível')")
  if med==1005:browser.check('economia zero é neutra',"document.querySelector('.summary-grid > :last-child').classList.contains('summary-neutral')")
  browser.js("document.querySelector('.comparison-header button').click()")
 browser.check('nenhuma exceção JavaScript',"true")
 browser.close();browser=None
 report['apiResponsesUnchanged']=initial==snapshot()
 report['success']=report['apiResponsesUnchanged'] and not report['browser']['runtimeErrors']
 before=ROOT/'docs/evidencias/u09/refinamento/antes/resultado.json'
 if before.exists():report['matchesBeforeApiSnapshot']=report['responseHash']==json.loads(before.read_text(encoding='utf-8'))['responseHash']
 report['controlledFixtures']=['falha de rede e carregamento','histórico vazio','histórico insuficiente','rótulos na virada de ano e mês parcial']
except Exception as e:report['success']=False;report['error']=str(e);raise
finally:
 if browser:browser.close()
 report['sourceHashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'frontend').rglob('*') if p.is_file()}
 (OUT/'resultado.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print('Capturas '+PHASE+': '+str(OUT),flush=True)
