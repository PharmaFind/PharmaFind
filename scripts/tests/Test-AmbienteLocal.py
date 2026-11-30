"""Homologacao Windows/PowerShell 5.1, somente MySQL e processos descartaveis.

python -u scripts/tests/Test-AmbienteLocal.py
Requer portas 8080/5501 livres. Nao para servicos nem conecta em bancos existentes.
Evidencias e datadir permanecem em TEMP; senhas existem somente em memoria.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
PS = str(Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe')
TABLES = ('MEDICAMENTO', 'FARMACIA', 'MEDICAMENTO_FARMACIA', 'HISTORICO_PRECO')


def require(value, message):
    if not value:
        raise AssertionError(message)


def free_port():
    with socket.socket() as connection:
        connection.bind(('127.0.0.1', 0))
        return connection.getsockname()[1]


def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(10)


def ps_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mysql-bin', type=Path, default=Path('C:/Program Files/MySQL/MySQL Server 8.0/bin'))
    parser.add_argument('--falhas-iniciais', action='store_true', help='Somente recusas iniciais, sem ocupar portas 8080/5501')
    parser.add_argument('--abrir-navegador', action='store_true', help='Exercita a abertura automatica do navegador padrao na rodada completa')
    parser.add_argument('--porta-controlada', action='store_true', help='Substitui SOMENTE a literal 5501 por porta livre nos PS1 da copia descartavel; nao comprova a porta original/CORS no navegador')
    args = parser.parse_args()
    require(os.name == 'nt', 'Este roteiro exige Windows real.')
    require(not (args.porta_controlada and args.abrir_navegador), 'Porta controlada nao valida CORS no navegador; nao usar --abrir-navegador.')
    frontend_port = free_port() if args.porta_controlada else 5501
    listeners = subprocess.run([PS, '-NoProfile', '-Command',
        '[Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners() | '
        f'Where-Object {{ $_.Port -in 8080,{frontend_port} }} | ForEach-Object {{ $_.Port }}'],
        text=True, capture_output=True, check=True)
    if not args.falhas_iniciais:
        require(not listeners.stdout.strip(), 'Portas ocupadas: ' + listeners.stdout.strip() + '; processos externos preservados.')
    output = Path(tempfile.mkdtemp(prefix='pharmafind_44_'))
    print(f'Evidencias: {output}', flush=True)
    # Copia independente com espacos: testa descoberta da raiz sem tocar no registro do usuario.
    project = output / 'clone com espacos'
    project.mkdir()
    for file in ('Iniciar-PharmaFind.ps1', 'Parar-PharmaFind.ps1', 'scripts/PharmaFind.Local.ps1',
                 'database/PharmaFindDB.sql', 'database/Inicializar-Demonstracao.cmd',
                 'database/seeds/demonstracao.sql', 'database/seeds/ceps-teste.json',
                 'database/migrations/004-imagem-medicamento.sql', 'database/seeds/historico-imagens.sql'):
        destination = project / file
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / file, destination)
    if args.porta_controlada:
        for file in ('Iniciar-PharmaFind.ps1', 'scripts/PharmaFind.Local.ps1'):
            path = project / file
            path.write_text(path.read_text(encoding='utf-8').replace('5501', str(frontend_port)), encoding='utf-8')
    shutil.copytree(ROOT / 'backend', project / 'backend', ignore=shutil.ignore_patterns('target', '__pycache__'))
    shutil.copytree(ROOT / 'frontend', project / 'frontend')
    report = {'inicioUtc': datetime.now(timezone.utc).isoformat(), 'checks': [], 'limitations': []}
    report['frontendPort'] = frontend_port
    report['sourceOverrides'] = ({'5501': frontend_port, 'files': ['Iniciar-PharmaFind.ps1', 'scripts/PharmaFind.Local.ps1']}
                                 if args.porta_controlada else {})
    report['sourceHashes'] = {file: hashlib.sha256((ROOT / file).read_bytes()).hexdigest() for file in (
        'Iniciar-PharmaFind.ps1', 'Parar-PharmaFind.ps1', 'scripts/PharmaFind.Local.ps1', 'scripts/tests/Test-AmbienteLocal.py',
        'backend/pom.xml', 'database/seeds/ceps-teste.json')}
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('DB_', 'SPRING_', 'LOGGING_', 'MYSQL_'))}
    port = free_port()
    report['mysqlPort'] = port
    db = external = None
    db_handle = None
    password = secrets.token_hex(24)
    state_path = None
    app_user = 'pf44_read'
    last_output = ''
    call_index = 0

    def check(name, condition=True):
        require(condition, name + ('\n' + last_output.replace(password, '[segredo omitido]') if not condition else ''))
        report['checks'].append(name)
        print('OK: ' + name, flush=True)

    def powershell(code, extra_env=None, timeout=60, cwd=None):
        nonlocal call_index
        call_index += 1
        log = output / f'powershell-{call_index:02d}.txt'
        # .NET Framework pode transmitir handles adicionais aos filhos. Arquivo
        # evita aguardar EOF de um pipe herdado por Java/Python que devem continuar vivos.
        with log.open('wb') as handle:
            result = subprocess.run([PS, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', code],
                                    cwd=cwd or output, env=dict(env, **(extra_env or {})),
                                    input=b'\n\n\n\n', stdout=handle, stderr=subprocess.STDOUT, timeout=timeout)
        result.stdout = log.read_text(encoding='utf-8', errors='replace')
        result.stderr = ''
        return result

    def sql(statement, database=None):
        command = [str(args.mysql_bin / 'mysql.exe'), '--no-defaults',
                   '--host=127.0.0.1', f'--port={port}', '--user=root', '--skip-password',
                   '--connect-timeout=2', '--batch', '--raw', '--skip-column-names', '--default-character-set=utf8mb4']
        if database:
            command.append(database)
        result = subprocess.run(command, input=statement, text=True, encoding='utf-8', capture_output=True,
                                env=env, timeout=30)
        require(result.returncode == 0, 'Consulta no MySQL descartavel falhou (SQL/segredos omitidos).')
        return result.stdout.strip()

    def hashes():
        return {table: hashlib.sha256(sql(f'SELECT * FROM {table} ORDER BY 1;', 'pharmafind_demo').encode()).hexdigest()
                for table in TABLES}

    def start(extra='', *, expect=0, user=app_user, secret=password, root=project, prefix='', timeout=700, no_browser=True):
        nonlocal last_output
        # Segredo recebido por ambiente so no wrapper; removido antes de iniciar qualquer ferramenta.
        mysql_argument = '' if '-MySqlPath' in extra else f'-MySqlPath {ps_quote(args.mysql_bin / "mysql.exe")} '
        code = ("$OutputEncoding=[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false); "
                "$secure=ConvertTo-SecureString $env:PF44_SECRET -AsPlainText -Force; "
                f"$qaCredential=New-Object Management.Automation.PSCredential({ps_quote(user)},$secure); "
                "Remove-Item Env:PF44_SECRET; " + prefix +
                f"& {ps_quote(root / 'Iniciar-PharmaFind.ps1')} -Credential $qaCredential "
                + mysql_argument + f"-MySqlPort {port} " + ('-NoBrowser ' if no_browser else '') + extra)
        result = powershell(code, {'PF44_SECRET': secret}, timeout)
        last_output = result.stdout + result.stderr
        (output / f'case-{len(report["checks"]):02d}.txt').write_text(result.stdout + result.stderr, encoding='utf-8')
        require(result.returncode == expect, f'Inicio: esperado {expect}, obtido {result.returncode}. '
                + (result.stdout + result.stderr).replace(secret, '[segredo omitido]'))
        return re.sub(r'\s+', ' ', result.stdout + result.stderr)

    def shutdown(root=project, expect=0):
        result = powershell(f"& {ps_quote(root / 'Parar-PharmaFind.ps1')}")
        require(result.returncode == expect, f'Encerramento retornou {result.returncode}, esperado {expect}.')
        return re.sub(r'\s+', ' ', result.stdout + result.stderr)

    def probe_schema(expect=0):
        # Executa as funcoes de producao contra MySQL real, sem depender das portas HTTP.
        code = ("$ErrorActionPreference='Stop'; "
                "$secure=ConvertTo-SecureString $env:PF44_SECRET -AsPlainText -Force; "
                f"$Credential=New-Object Management.Automation.PSCredential('{app_user}',$secure); Remove-Item Env:PF44_SECRET; "
                f". {ps_quote(project / 'scripts/PharmaFind.Local.ps1')}; $context=Get-PharmaFindContext; "
                f"$mysql={ps_quote(args.mysql_bin / 'mysql.exe')}; $MySqlPort={port}; "
                "$t=$null; $e=$null; "
                f"$ast=[Management.Automation.Language.Parser]::ParseFile({ps_quote(project / 'Iniciar-PharmaFind.ps1')},[ref]$t,[ref]$e); "
                "foreach($name in @('Invoke-LocalTool','Invoke-MySqlRead','Assert-MySqlSchema')) { "
                "$fn=$ast.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name},$true); "
                ". ([scriptblock]::Create($fn.Extent.Text)) }; Assert-MySqlSchema; Write-Output 'SCHEMA_OK'")
        result = powershell(code, {'PF44_SECRET': password})
        if result.returncode != expect:
            print('Metadados CHECK publicos: ' + sql("SELECT CONSTRAINT_NAME,CHECK_CLAUSE FROM information_schema.CHECK_CONSTRAINTS WHERE CONSTRAINT_SCHEMA='pharmafind_demo';"), flush=True)
        require(result.returncode == expect, 'Sondagem do esquema: ' + (result.stdout + result.stderr).replace(password, '[segredo omitido]'))
        return re.sub(r'\s+', ' ', result.stdout + result.stderr)

    def initialize_db():
        nonlocal db, db_handle
        db_handle = (output / 'mysql.log').open('w', encoding='utf-8')
        db = subprocess.Popen([str(args.mysql_bin / 'mysqld.exe'), '--no-defaults', f'--datadir={output / "data"}',
                               f'--port={port}', '--bind-address=127.0.0.1', '--mysqlx=OFF', '--skip-log-bin',
                               '--default-time-zone=+00:00', '--console'], stdout=db_handle, stderr=subprocess.STDOUT, env=env)
        deadline = time.monotonic() + 60
        while True:
            try:
                identity = sql('SELECT @@datadir,@@port,@@bind_address;').split('\t')
                require(Path(identity[0]).resolve() == (output / 'data').resolve()
                        and int(identity[1]) == port and identity[2] == '127.0.0.1', 'Identidade da instancia isolada')
                return
            except AssertionError:
                require(db.poll() is None and time.monotonic() < deadline, 'Instancia isolada nao iniciou')
                time.sleep(.3)

    def shutdown_mysql():
        # MySQL no Windows pode ter monitor + servidor. SHUTDOWN normal encerra
        # ambos; terminate() somente no monitor deixaria o filho ativo.
        identity = sql('SELECT @@datadir,@@port;').split('\t')
        require(Path(identity[0]).resolve() == (output / 'data').resolve() and int(identity[1]) == port,
                'Datadir/porta divergentes: encerramento MySQL recusado')
        result = subprocess.run([str(args.mysql_bin / 'mysqladmin.exe'), '--no-defaults',
                                 '--host=127.0.0.1', f'--port={port}', '--user=root', '--skip-password',
                                 '--connect-timeout=2', 'shutdown'], env=env, capture_output=True, timeout=30)
        require(result.returncode == 0, 'MySQL proprio nao confirmou shutdown')
        if db.poll() is None:
            db.wait(20)

    try:
        check('PowerShell 5.1 real', powershell('$PSVersionTable.PSVersion.ToString()').stdout.strip().startswith('5.1.'))
        subprocess.run([str(args.mysql_bin / 'mysqld.exe'), '--no-defaults', '--initialize-insecure',
                        f'--datadir={output / "data"}'], check=True, capture_output=True, env=env, timeout=120)
        check('MySQL desligado: falha segura na porta isolada', 'MySQL nao responde' in start(expect=1))
        initialize_db()
        check('MySQL real iniciado em loopback e datadir exclusivo', db.poll() is None)
        # Cria conta apenas nesta instancia nova, usando SQL via stdin e sem general log.
        sql(f"CREATE USER '{app_user}'@'127.0.0.1' IDENTIFIED BY '{password}'; "
            f"GRANT SELECT ON pharmafind_demo.* TO '{app_user}'@'127.0.0.1';")
        check('Credenciais incorretas recusadas sem vazar senha', 'autenticacao' in start(expect=1, secret='senha-incorreta-controlada'))
        check('Banco ausente: recusa sem confirmacao', 'Criacao cancelada' in start(expect=1, prefix="function Read-Host { 'n' }; "))
        check('Banco ausente continua ausente', sql("SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='pharmafind_demo';") == '0')
        # Executa o inicializador OFICIAL contra instancia recem-criada, sem senha apenas no teste.
        initialized = subprocess.run([str(project / 'database/Inicializar-Demonstracao.cmd'), str(args.mysql_bin / 'mysql.exe'),
                                      '--criar', '', str(port), '--sem-senha'], env=env, text=True,
                                     capture_output=True, timeout=60)
        (output / 'inicializador.txt').write_text(initialized.stdout + initialized.stderr, encoding='utf-8')
        check('Banco novo pelo inicializador oficial em MySQL descartavel', initialized.returncode == 0)
        before = hashes()
        check('Esquema existente compativel com conta SELECT, sem escrita', 'SCHEMA_OK' in probe_schema())
        check('Ferramenta Java ausente', 'Ferramenta ausente' in start('-JavaHome C:\\pf44-ausente', expect=1))
        check('Ferramenta Maven ausente', 'Ferramenta ausente' in start('-MavenPath C:\\pf44-ausente\\mvn.cmd', expect=1))
        check('Ferramenta Python ausente', 'Ferramenta ausente' in start('-PythonPath C:\\pf44-ausente\\python.exe', expect=1))
        check('Ferramenta MySQL ausente', 'Ferramenta ausente' in start('-MySqlPath C:\\pf44-ausente\\mysql.exe', expect=1))
        sql('ALTER TABLE MEDICAMENTO MODIFY APRESENTACAO VARCHAR(150) NULL;', 'pharmafind_demo')
        check('Esquema incompativel recusado', 'Esquema incompativel' in probe_schema(expect=1))
        sql('ALTER TABLE MEDICAMENTO MODIFY APRESENTACAO VARCHAR(150) NOT NULL;', 'pharmafind_demo')
        if args.falhas_iniciais:
            check('Dados preservados nas recusas iniciais', hashes() == before)
            report['success'] = True
            report['limitations'].append('Rodada parcial --falhas-iniciais, sem inicializacao HTTP completa.')
            return
        # Porta ocupada por processo externo conhecido do harness; startup nao deve encerra-lo.
        for occupied in (8080, frontend_port):
            external = subprocess.Popen([shutil.which('python'), '-m', 'http.server', str(occupied), '--bind', '127.0.0.1'],
                                        cwd=output, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(.6)
            check(f'Porta {occupied} ocupada: recusa e processo externo preservado',
                  f'Porta {occupied} ocupada' in start(expect=1) and external.poll() is None)
            stop(external)
        check('Dados preservados nas recusas', hashes() == before)
        started_output = start(no_browser=not args.abrir_navegador)
        check('Inicializacao completa Java/MySQL/Python real com conta SELECT', '[6/6] PharmaFind pronto' in started_output)
        if args.abrir_navegador:
            check('Solicitacao real de abertura do navegador sem erro', 'Nao foi possivel abrir' not in started_output)
        state_result = powershell(f". {ps_quote(project / 'scripts/PharmaFind.Local.ps1')}; (Get-PharmaFindContext).State")
        state_path = Path(state_result.stdout.strip())
        state = json.loads(state_path.read_text(encoding='utf-8-sig'))
        check('Dois processos identificados, raiz independente do cwd', len(state['Processes']) == 2 and Path(state['Root']) == project)
        with urllib.request.urlopen('http://127.0.0.1:8080/api/v1/medicamentos?termo=Dipi', timeout=5) as response:
            medications = json.load(response)
        check('Consulta real da API: duas apresentacoes exatas', medications['quantidade'] == 2)
        request = urllib.request.Request('http://127.0.0.1:8080/api/v1/medicamentos/1001/comparacao',
                                         data=b'{}', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(request, timeout=5) as response:
            comparison = json.load(response)
        check('Comparacao real: menor 8.99, media 9.99 e economia 2.00', comparison['resumo'] == {
            'totalOfertas': 3, 'totalDisponiveis': 2, 'menorPreco': 8.99, 'mediaPreco': 9.99, 'economiaPotencial': 2.0})
        request = urllib.request.Request('http://127.0.0.1:8080/api/v1/medicamentos/1001/comparacao',
            data=b'{"ordenacao":"distancia","localizacao":{"origem":"cep","cep":"72429005"}}',
            headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(request, timeout=5) as response:
            located = json.load(response)
        check('U05 integrada ao launcher U08: mapa no JAR e distancia por CEP',
              located['localizacao']['status'] == 'calculavel' and located['ordenacaoAplicada'] == 'distancia'
              and all(offer['distanciaKm'] is not None for offer in located['ofertasDisponiveis'])
              and located['resumo'] == comparison['resumo'])
        with urllib.request.urlopen(f'http://127.0.0.1:{frontend_port}/consulta.html', timeout=5) as response:
            check('Frontend HTTP real', response.status == 200 and b'PharmaFind' in response.read())
        check('Repeticao nao duplica processos', 'ja esta ativo' in start()
              and json.loads(state_path.read_text()) == state)
        check('Hashes das quatro tabelas preservados pela aplicacao', hashes() == before)
        # Processo externo em outra porta continua vivo durante encerramento.
        external = subprocess.Popen([shutil.which('python'), '-m', 'http.server', str(free_port()), '--bind', '127.0.0.1'],
                                    env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        killed = powershell(f". {ps_quote(project / 'scripts/PharmaFind.Local.ps1')}; "
                            "$c=Get-PharmaFindContext; $s=Read-PharmaFindState $c; "
                            "$e=$s.Processes | Where-Object { $_.Role -eq 'backend' }; "
                            "$p=Get-PharmaFindProcess $s $e; $p.Kill(); $p.WaitForExit(); $p.Dispose()")
        require(killed.returncode == 0, 'Falha ao preparar execucao parcial exclusiva do teste')
        check('Execucao parcial recusada sem duplicar frontend', 'Execucao anterior incompleta' in start(expect=1))
        check('Encerramento seguro dos processos proprios', 'Encerramento concluido' in shutdown() and not state_path.exists())
        check('MySQL e processo externo preservados', db.poll() is None and external.poll() is None and hashes() == before)
        check('Encerramento repetido sem erro', 'Nao ha processos' in shutdown())
        # Registro adulterado aponta para PID externo, mas mantem identidade original: recusar.
        stale = json.loads(json.dumps(state))
        stale['Processes'] = [stale['Processes'][0]]
        stale['Processes'][0]['Id'] = external.pid
        state_path.write_text(json.dumps(stale), encoding='utf-8')
        check('PID externo/registro divergente preservado', 'nao confirmada' in shutdown(expect=1) and external.poll() is None)
        # PID do backend anterior ja encerrou; tratar registro obsoleto sem encerrar outro programa.
        state_path.write_text(json.dumps(state), encoding='utf-8')
        check('Registros de processos ja encerrados removidos', 'Ja encerrado' in shutdown() and not state_path.exists())
        state_path.write_text('{invalido', encoding='utf-8')
        check('Registro corrompido recusado', 'Registro ilegivel' in shutdown(expect=1) and external.poll() is None)
        state_path.unlink()
        # Falha real do Java: JAR invalido em outra copia; Maven fixture nao altera o repo.
        broken = output / 'clone falha backend'
        shutil.copytree(project, broken, ignore=shutil.ignore_patterns('target'))
        (broken / 'backend/target').mkdir()
        (broken / 'backend/target/pharmafind-backend-0.0.1-SNAPSHOT.jar').write_bytes(b'jar invalido de teste')
        fake_maven = output / 'maven controlado.cmd'
        fake_maven.write_text('@echo off\nexit /b 0\n', encoding='ascii')
        failure_output = start(f'-MavenPath {ps_quote(fake_maven)}', root=broken, expect=1)
        check('Falha real de inicializacao Java limpa processos proprios',
              'Backend encerrou' in failure_output or 'Processo terminou antes do registro' in failure_output)
        # Java real permanece ativo, mas nao publica API: exercita prazo e cleanup por identidade.
        sleeper = output / 'Espera.java'
        sleeper.write_text('public class Espera { public static void main(String[] args) throws Exception { Thread.sleep(60000); } }', encoding='ascii')
        subprocess.run([shutil.which('javac'), str(sleeper)], check=True, capture_output=True, env=env, timeout=30)
        subprocess.run([shutil.which('jar'), '--create', '--file', str(broken / 'backend/target/pharmafind-backend-0.0.1-SNAPSHOT.jar'),
                        '--main-class', 'Espera', '-C', str(output), 'Espera.class'], check=True, capture_output=True, env=env, timeout=30)
        check('Timeout real de API sem resposta encerra Java proprio',
              'API nao respondeu corretamente em 5 segundos' in start(f'-MavenPath {ps_quote(fake_maven)} -TimeoutSeconds 5', root=broken, expect=1))
        check('Dados preservados apos falhas do backend', hashes() == before)
        report['limitations'] += [
            'SCM/UAC interativo nao acionado: servicos compartilhados preservados. MySQL ativo/inativo testado em instancia real descartavel.',
            'Criacao oficial executada com --sem-senha somente na instancia isolada; prompts root interativos ainda exigem validacao humana.',
            ('Navegador padrao acionado; pagina/API verificadas por HTTP. Sem auditoria visual nesta suite.' if args.abrir_navegador
             else 'Navegador suprimido com -NoBrowser nos testes; pagina e API verificadas por HTTP real.'),
            'Executado neste computador Windows; Windows 10 e onboarding por outro integrante nao comprovados.'
        ]
        if args.porta_controlada:
            report['limitations'].append('Porta 5501 externa preservada. Fluxo completo testado em copia dos PS1 substituindo apenas essa literal; nao comprova execucao nas portas originais nem CORS/fluxo visual do navegador.')
        check('Nenhuma senha nos registros/saidas persistidos', all(password not in path.read_text(encoding='utf-8', errors='replace')
              for path in list(output.glob('*.txt')) + [output / 'mysql.log']))
        report['success'] = True
    except Exception as error:
        report['success'] = False
        report['error'] = str(error)
        raise
    finally:
        # Apenas registro da copia exclusiva criada por este harness.
        try:
            shutdown()
        except Exception:
            pass
        stop(external)
        if db:
            try:
                shutdown_mysql()
                report['mysqlStopped'] = True
            except Exception as error:
                report['mysqlStopped'] = False
                report['cleanupError'] = str(error)
                report['success'] = False
                stop(db)
        if db_handle:
            db_handle.close()
        report['fimUtc'] = datetime.now(timezone.utc).isoformat()
        (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'Relatorio: {output / "report.json"}', flush=True)
        if report.get('mysqlStopped') is False and not report.get('error'):
            raise RuntimeError('Encerramento MySQL exclusivo falhou; consulte report.json')


if __name__ == '__main__':
    main()
