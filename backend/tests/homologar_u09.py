"""U09: MySQL novo e isolado, migração, seed, HTTP e navegador reais.
Uso: python -u backend/tests/homologar_u09.py (requer JAR compilado e websocket-client).
Nunca conecta ao MySQL instalado como serviço nem altera pharmafind_demo preexistente.
"""
from pathlib import Path
import base64, hashlib, json, os, secrets, socket, subprocess, tempfile, time, urllib.request, urllib.error
from homologar import free_port, stop, require
from homologar_u06 import BrowserQA

ROOT = Path(__file__).resolve().parents[2]
MYSQL = Path('C:/Program Files/MySQL/MySQL Server 8.0/bin')
OUT = ROOT / 'docs/evidencias/u09'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='pharmafind_u09_'))
    report = {'checks': [], 'http': [], 'datadir': str(work / 'data')}
    env = {k:v for k,v in os.environ.items() if not k.startswith(('DB_', 'SPRING_', 'LOGGING_')) and k not in ('MYSQL_PWD','DEBUG')}
    port, api = free_port(), free_port()
    app = db = browser = None
    handles = []
    def check(name, value):
        report['checks'].append({'name':name,'passed':bool(value)})
        print(('PASS ' if value else 'FAIL ')+name, flush=True)
        require(value,name)
    def sql(s, database='pharmafind_demo', expected=0):
        cmd=[str(MYSQL/'mysql.exe'),'--no-defaults','--host=127.0.0.1',f'--port={port}','--user=root','--skip-password','--default-character-set=utf8mb4','--batch','--raw','--skip-column-names','--skip-force']
        if database: cmd.append(database)
        result=subprocess.run(cmd,input=s,text=True,encoding='utf-8',capture_output=True,env=env,timeout=40)
        require((result.returncode==0)==(expected==0),'Resultado SQL inesperado; dados isolados em '+str(work))
        return result.stdout.strip()
    def file(p): return (ROOT/p).read_text(encoding='utf-8')
    def hashes(tables=('MEDICAMENTO','FARMACIA','MEDICAMENTO_FARMACIA','HISTORICO_PRECO')):
        return {t:hashlib.sha256(sql(f'SELECT * FROM {t} ORDER BY 1;').encode()).hexdigest() for t in tables}
    def http(path, status=200):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{api}/api/v1/medicamentos/'+path,timeout=20) as response:
                code,raw=response.status,response.read().decode()
        except urllib.error.HTTPError as e: code,raw=e.code,e.read().decode()
        report['http'].append({'path':path,'status':code})
        require(code==status,'HTTP inesperado '+path+': '+str(code))
        return json.loads(raw)
    def shot_history(name):
        rect=browser.js("(()=>{const r=document.querySelector('.history-panel:not([hidden])').getBoundingClientRect(); return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height,scale:1}})()")
        result=browser.command('Page.captureScreenshot',{'captureBeyondViewport':True,'clip':rect})
        (OUT/(name+'.png')).write_bytes(base64.b64decode(result['data']))
    try:
        subprocess.run([str(MYSQL/'mysqld.exe'),'--no-defaults','--initialize-insecure',f'--datadir={work / "data"}'],env=env,capture_output=True,check=True,timeout=120)
        log=(work/'mysql.log').open('w',encoding='utf-8'); handles.append(log)
        db=subprocess.Popen([str(MYSQL/'mysqld.exe'),'--no-defaults',f'--datadir={work / "data"}',f'--port={port}','--bind-address=127.0.0.1','--mysqlx=OFF','--skip-log-bin','--default-time-zone=+00:00','--console'],env=env,stdout=log,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+60
        while True:
            try:
                identity=sql('SELECT @@datadir,@@port,@@version;',None).split('\t'); break
            except Exception:
                require(db.poll() is None and time.monotonic()<deadline,'MySQL não iniciou'); time.sleep(.2)
        check('instância MySQL exclusiva',Path(identity[0]).resolve()==(work/'data').resolve() and int(identity[1])==port)
        report['mysqlVersion']=identity[2]
        sql('CREATE DATABASE pharmafind_demo CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;',None)
        # Simula banco U01 existente sem coluna de imagem, com dados preservados.
        sql(file('database/PharmaFindDB.sql').replace('    IMAGEM_URL VARCHAR(255),\n',''))
        sql(file('database/seeds/demonstracao.sql'))
        before=sql('SELECT ID_MEDICAMENTO_FARMACIA,ID_MEDICAMENTO,ID_FARMACIA,PRECO,DISPONIVEL,DATA_ATUALIZACAO FROM MEDICAMENTO_FARMACIA ORDER BY 1;')
        # Usa o atualizador PowerShell real, credencial somente desta instância descartável.
        ps="& './database/Atualizar-DemonstracaoU09.ps1' -MySqlPath '"+str(MYSQL/'mysql.exe')+f"' -MySqlPort {port} -Credential (New-Object Management.Automation.PSCredential('root',(New-Object Security.SecureString)))"
        for _ in range(2):
            result=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-Command',ps],cwd=ROOT,env=env,capture_output=True,text=True,timeout=90)
            require(result.returncode==0,'Atualizador PowerShell falhou: '+result.stdout+result.stderr)
        check('migração 004 e atualizador PS reexecutáveis',sql("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='pharmafind_demo' AND COLUMN_NAME='IMAGEM_URL';")=='1')
        check('12 ofertas anteriores preservadas',before==sql('SELECT ID_MEDICAMENTO_FARMACIA,ID_MEDICAMENTO,ID_FARMACIA,PRECO,DISPONIVEL,DATA_ATUALIZACAO FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO_FARMACIA<=3012 ORDER BY 1;'))
        check('13 ofertas e 91 pontos sem duplicatas',sql('SELECT COUNT(*) FROM MEDICAMENTO_FARMACIA;')=='13' and sql('SELECT COUNT(*) FROM HISTORICO_PRECO;')=='91')
        check('6 imagens locais recuperadas do MySQL',all((ROOT/'frontend'/x).is_file() for x in sql('SELECT IMAGEM_URL FROM MEDICAMENTO;').splitlines()))
        seeded=hashes()
        sql(file('database/seeds/demonstracao.sql'))
        sql(file('database/seeds/historico-imagens.sql'))
        check('reexecução das duas seeds preserva hashes',seeded==hashes())
        # Conflito em histórico mantém todos os registros e imagens, sem sobrescrita.
        sql('UPDATE HISTORICO_PRECO SET PRECO=PRECO+0.01 WHERE ID_HISTORICO_PRECO=1;')
        conflict=hashes(); sql(file('database/seeds/historico-imagens.sql'),expected=1)
        check('seed conflitante recusa carga sem alterar dados',conflict==hashes())
        sql('UPDATE HISTORICO_PRECO SET PRECO=PRECO-0.01 WHERE ID_HISTORICO_PRECO=1;')
        # Instalação limpa pelo inicializador real, sem tocar no alvo acima.
        clone='pharmafind_u01_test_inicializado_'+secrets.token_hex(4)
        for mode in ('--criar','--reaplicar'):
            result=subprocess.run([str(ROOT/'database/Inicializar-Demonstracao.cmd'),str(MYSQL/'mysql.exe'),mode,clone,str(port),'--sem-senha'],cwd=ROOT,env=env,capture_output=True,timeout=60)
            require(result.returncode==0,'Inicializador real falhou: '+result.stdout.decode(errors='replace')+result.stderr.decode(errors='replace'))
        check('instalação limpa automatizada e reaplicação',sql('SELECT COUNT(*) FROM HISTORICO_PRECO;',clone)=='91')
        password=secrets.token_hex(20)
        sql(f"CREATE USER 'u09_http'@'127.0.0.1' IDENTIFIED BY '{password}'; GRANT SELECT ON pharmafind_demo.* TO 'u09_http'@'127.0.0.1';",None)
        appenv=dict(env,DB_URL=f'jdbc:mysql://127.0.0.1:{port}/pharmafind_demo?allowPublicKeyRetrieval=true&useSSL=false',DB_USERNAME='u09_http',DB_PASSWORD=password)
        app_log=(work/'app.log').open('w',encoding='utf-8');handles.append(app_log)
        app=subprocess.Popen(['java','-jar',str(ROOT/'backend/target/pharmafind-backend-0.0.1-SNAPSHOT.jar'),f'--server.port={api}','--server.address=127.0.0.1','--spring.datasource.hikari.connection-timeout=1500'],env=appenv,stdout=app_log,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+60
        while True:
            try: http('1001');break
            except Exception:
                require(app.poll() is None and time.monotonic()<deadline,'API não iniciou');time.sleep(.3)
        pairs=[list(map(int,x.split('\t'))) for x in sql('SELECT ID_MEDICAMENTO,ID_FARMACIA FROM MEDICAMENTO_FARMACIA ORDER BY 1,2;').splitlines()]
        for m,f in pairs:
            d=http(f'{m}/historico?farmaciaId={f}')
            current=sql(f'SELECT PRECO FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO={m} AND ID_FARMACIA={f};')
            check(f'histórico completo e preço atual consistente {m}/{f}',len(d['meses'])==6 and all(p['preco'] is not None for p in d['meses']) and float(current)==d['meses'][-1]['preco'] and d['status']=='disponivel')
            (OUT/f'historico-{m}-{f}.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
        check('isolamento por apresentação',http('1001/historico?farmaciaId=2001')['meses'][-1]['preco']!=http('1002/historico?farmaciaId=2001')['meses'][-1]['preco'])
        for path in ('0/historico?farmaciaId=2001','abc/historico?farmaciaId=2001','1001/historico','1001/historico?farmaciaId=0','1001/historico?farmaciaId=abc','1001/historico?farmaciaId=2147483648'):
            http(path,400)
        for path in ('9999/historico?farmaciaId=2001','1001/historico?farmaciaId=9999','1001/historico?farmaciaId=2004'):
            http(path,404)
        check('erros HTTP de IDs e referências',True)
        # Fixtures separadas preservam a experiência demonstrativa.
        sql("INSERT INTO MEDICAMENTO (ID_MEDICAMENTO,NOME,PRINCIPIO_ATIVO,CATEGORIA,DOSAGEM,APRESENTACAO,DESCRICAO) VALUES (9001,'QA vazio','QA','QA','1 mg','1 unidade','Fixture'); INSERT INTO MEDICAMENTO_FARMACIA (ID_MEDICAMENTO_FARMACIA,ID_MEDICAMENTO,ID_FARMACIA,PRECO,DISPONIVEL) VALUES (9001,9001,2001,10,1);")
        check('histórico vazio sem zeros',http('9001/historico?farmaciaId=2001')['status']=='vazio')
        sql("INSERT INTO HISTORICO_PRECO (ID_MEDICAMENTO_FARMACIA,DATA_REGISTRO,PRECO) VALUES (9001,DATE(UTC_TIMESTAMP()-INTERVAL 3 HOUR),10);")
        check('apenas um mês sem variação inventada',http('9001/historico?farmaciaId=2001')['indicadores']['periodo'] is None)
        sql("INSERT INTO MEDICAMENTO (ID_MEDICAMENTO,NOME,PRINCIPIO_ATIVO,CATEGORIA,DOSAGEM,APRESENTACAO,DESCRICAO) VALUES (9002,'QA sem histórico','QA','QA','1 mg','1 unidade','Fixture'); INSERT INTO MEDICAMENTO_FARMACIA (ID_MEDICAMENTO_FARMACIA,ID_MEDICAMENTO,ID_FARMACIA,PRECO,DISPONIVEL) VALUES (9002,9002,2001,10,1);")
        stable=hashes()
        report['httpPort']=api
        browser=BrowserQA(ROOT,OUT,report)
        browser.goto('consulta.html?termo=Dipi'); browser.wait("document.querySelectorAll('.offer-button').length===2")
        browser.check('imagens dinâmicas do catálogo',"[...document.querySelectorAll('.product-card img')].every(i=>i.complete && i.naturalWidth>0 && i.getAttribute('src').startsWith('assets/'))")
        browser.shot('catalogo-desktop'); browser.select(0,keyboard=True)
        browser.check('histórico fechado sem requisição',"document.querySelectorAll('.history-panel:not([hidden])').length===0")
        browser.js("window.historyCalls=0; window.realFetch=fetch; window.fetch=(...a)=>{if(String(a[0]).includes('/historico?'))historyCalls++;return realFetch(...a)}; document.querySelector('.history-toggle').focus()")
        browser.key('Enter');browser.wait("document.querySelector('.history-panel canvas')!==null")
        browser.check('duas séries e cores segmentadas',"Object.values(Chart.instances).length===1 && Object.values(Chart.instances)[0].data.datasets.length===2 && Object.values(Chart.instances)[0].data.datasets[0].tension===0 && typeof Object.values(Chart.instances)[0].data.datasets[0].segment.borderColor==='function'")
        browser.check('quatro indicadores',"document.querySelectorAll('.history-indicator').length===4")
        browser.js("document.querySelector('.history-toggle').click(); document.querySelector('.history-toggle').click()")
        browser.wait("Object.values(Chart.instances).length===1")
        browser.check('reabertura usa cache',"historyCalls===1")
        browser.js("document.querySelectorAll('.history-toggle')[1].click()")
        browser.wait("Object.values(Chart.instances).length===2")
        browser.check('cards independentes',"document.querySelectorAll('.history-toggle[aria-expanded=true]').length===2")
        browser.js("document.querySelectorAll('.history-toggle')[1].click(); const c=Object.values(Chart.instances)[0]; c.tooltip.setActiveElements([{datasetIndex:0,index:5},{datasetIndex:1,index:5}],{x:200,y:100});c.update()")
        browser.check('tooltip completo',"Object.values(Chart.instances)[0].tooltip.beforeBody.join(' ').includes('farmácia(s) na amostra')")
        shot_history('historico-desktop')
        for width in (320,390,768,1280):
            browser.size(width); time.sleep(.2)
            browser.check(f'sem rolagem horizontal {width}',"document.documentElement.scrollWidth<=innerWidth")
            if width==390: shot_history('historico-mobile')
        browser.size(1280)
        browser.js("document.querySelector('.comparison-header button').click()")
        browser.check('gráficos destruídos ao voltar',"Object.values(Chart.instances).length===0")
        # Fallback ausente, inseguro e arquivo inexistente, sem loop.
        browser.check('fallback para imagem ausente e insegura',"(()=>{const i=document.createElement('img');configurarImagem(i,{nome:'A',dosagem:'1',apresentacao:'A',imagemUrl:'javascript:alert(1)'});return i.getAttribute('src')==='medicamento-placeholder.svg'})()")
        browser.js("const i=document.querySelector('.product-card img'); configurarImagem(i,{nome:'A',dosagem:'1',apresentacao:'A',imagemUrl:'assets/medicamentos/ausente.svg'})")
        browser.wait("document.querySelector('.product-card img').getAttribute('src')==='medicamento-placeholder.svg' && document.querySelector('.product-card img').complete")
        browser.check('arquivo inexistente cai no fallback sem loop',"document.querySelector('.product-card img').naturalWidth>0")
        browser.select(0)
        browser.js("window.fetch=()=>Promise.reject(new Error('Falha controlada')); document.querySelector('.history-toggle').click()")
        browser.wait("document.querySelector('.history-panel button')!==null")
        browser.js("window.fetch=realFetch; document.querySelector('.history-panel button').click()")
        browser.wait("document.querySelector('.history-panel canvas')!==null")
        browser.check('erro de comunicação permite nova tentativa',"true")
        browser.js("document.querySelector('.comparison-header button').click()")
        browser.select(0)
        browser.js("window.pendingHistory=[];window.fetch=(...a)=>String(a[0]).includes('/historico?')?new Promise(resolve=>pendingHistory.push(resolve)):realFetch(...a);document.querySelector('.history-toggle').click();document.querySelector('.history-toggle').click()")
        browser.js("pendingHistory[0](new Response(JSON.stringify("+json.dumps(http('1002/historico?farmaciaId=2001'))+")))")
        time.sleep(.2)
        browser.check('fechamento durante requisição não cria gráfico',"Object.values(Chart.instances).length===0")
        browser.js("document.querySelector('.comparison-header button').click(); window.fetch=realFetch")
        browser.search('QA sem histórico');browser.wait("document.querySelectorAll('.offer-button').length===1");browser.select(0)
        browser.js("document.querySelector('.history-toggle').click()")
        browser.wait("document.querySelector('.history-notice')!==null")
        browser.check('estado vazio real sem gráfico inventado',"document.querySelector('.history-notice').textContent.includes('não possui histórico') && document.querySelector('.history-panel canvas')===null")
        browser.js("document.querySelector('.comparison-header button').click()")
        browser.search('QA vazio');browser.wait("document.querySelectorAll('.offer-button').length===1");browser.select(0)
        browser.js("document.querySelector('.history-toggle').click()")
        browser.wait("document.querySelector('.history-notice')!==null")
        browser.check('estado insuficiente real',"document.querySelector('.history-notice').textContent.includes('apenas um mês')")
        browser.close();browser=None
        check('navegador sem exceções JavaScript',not report['browser']['runtimeErrors'])
        check('consultas HTTP/browser preservam banco',stable==hashes())
        # Registro controlado: preço e ponto diário atômicos, última atualização do dia vence.
        script=file('database/Registrar-Preco.sql')
        for preco in ('11','12','12'):
            sql('SET @oferta=9001,@novo_preco='+preco+';'+script)
        check('persistência preço e histórico diário sem duplicata',sql('SELECT COUNT(*),MAX(PRECO) FROM HISTORICO_PRECO WHERE ID_MEDICAMENTO_FARMACIA=9001;')=='1\t12.00' and sql('SELECT PRECO FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO_FARMACIA=9001;')=='12.00')
        before=hashes();sql('SET @oferta=9001,@novo_preco=0;'+script,expected=1)
        check('preço inválido reverte ambas as escritas',before==hashes())
        for valores in ('@oferta=999999,@novo_preco=5','@oferta=9001,@novo_preco=5.001'):
            sql('SET '+valores+';'+script,expected=1)
        check('gravação recusa oferta ausente e fração menor que centavo',before==hashes())
        sql('SHUTDOWN;',None);db.wait(timeout=30)
        check('banco indisponível responde 503',http('1001/historico?farmaciaId=2001',503)['erro']['codigo']=='DADOS_INDISPONIVEIS')
        report['success']=True
    except Exception as e:
        report['success']=False;report['error']=str(e);raise
    finally:
        if browser: browser.close()
        stop(app)
        if db and db.poll() is None:
            try: sql('SHUTDOWN;',None);db.wait(timeout=30)
            except Exception: stop(db)
        for h in handles:h.close()
        report['processesStopped']=all(p is None or p.poll() is not None for p in (app,db))
        report['sourceHashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for parent in ('backend/src','frontend','database') for p in (ROOT/parent).rglob('*') if p.is_file()}
        report['sourceHashes']['backend/tests/homologar_u09.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        (OUT/'resultado.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print('Evidências: '+str(OUT),flush=True)

if __name__=='__main__':main()
