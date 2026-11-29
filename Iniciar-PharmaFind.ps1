#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$JavaHome = '',
    [string]$MavenPath = '',
    [string]$PythonPath = '',
    [string]$MySqlPath = $env:PHARMAFIND_MYSQL_PATH,
    [ValidateRange(1,65535)][int]$MySqlPort = 3306,
    [ValidatePattern('^[A-Za-z0-9_.-]*$')][string]$MySqlService = '',
    [Management.Automation.PSCredential]$Credential,
    [ValidateRange(5,600)][int]$TimeoutSeconds = 120,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'scripts\PharmaFind.Local.ps1')

function Resolve-Tool([string]$Explicit, [string]$Name) {
    if ($Explicit) {
        if (-not (Test-Path -LiteralPath $Explicit -PathType Leaf)) { throw "Ferramenta ausente: $Name. Confira o caminho informado." }
        return (Resolve-Path -LiteralPath $Explicit).Path
    }
    $command = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $command) { throw "Ferramenta ausente: $Name. Instale/configure conforme o README ou informe um caminho alternativo." }
    return $command.Source
}

function Invoke-LocalTool($Info, [string]$InputText = '', [int]$LimitSeconds = 30) {
    $Info.RedirectStandardInput = $true
    $Info.RedirectStandardOutput = $true
    $Info.RedirectStandardError = $true
    $Info.StandardOutputEncoding = [Text.Encoding]::UTF8
    $process = New-Object Diagnostics.Process
    $process.StartInfo = $Info
    try {
        $null = $process.Start()
        # O segredo ja foi copiado para o ambiente do filho; nao fica no StartInfo.
        $Info.EnvironmentVariables.Remove('MYSQL_PWD')
        $outTask = $process.StandardOutput.ReadToEndAsync()
        $errTask = $process.StandardError.ReadToEndAsync()
        $process.StandardInput.Write($InputText)
        $process.StandardInput.Close()
        if (-not $process.WaitForExit($LimitSeconds * 1000)) {
            $process.Kill(); $process.WaitForExit()
            throw 'Tempo limite ao executar ferramenta local.'
        }
        [pscustomobject]@{ Code = $process.ExitCode; Output = $outTask.Result.Trim(); ErrorText = $errTask.Result.Trim() }
    } finally { $process.Dispose() }
}

function Invoke-MySqlRead([string]$Sql, [switch]$Database) {
    $arguments = @('--no-defaults','--protocol=TCP','--host=127.0.0.1',"--port=$MySqlPort",
        "--user=$($Credential.UserName)",'--connect-timeout=5','--default-character-set=utf8mb4','--batch','--raw','--skip-column-names','--skip-force')
    if ($Database) { $arguments += 'pharmafind_demo' }
    $info = New-PharmaFindStartInfo $mysql $arguments $context.Root
    # MySQL 8.0 ainda le .mylogin.cnf com --no-defaults. Selecionar um arquivo
    # inexistente evita perfis herdados, sem exigir --no-login-paths (8.4+).
    $info.EnvironmentVariables['MYSQL_TEST_LOGIN_FILE'] = Join-Path $context.Directory ([guid]::NewGuid().ToString('N') + '.no-login')
    $info.EnvironmentVariables['MYSQL_PWD'] = $Credential.GetNetworkCredential().Password
    $result = Invoke-LocalTool $info $Sql
    if ($result.Code -ne 0) {
        # Nao reproduzir stderr/SQL de processos que receberam credenciais.
        throw 'MySQL: autenticacao, permissao ou consulta falhou. Confira usuario/senha, porta e acesso SELECT ao banco (README). Nenhum dado foi alterado.'
    }
    return $result.Output
}

function Assert-MySqlSchema {
    # Compara metadados de leitura ao DDL oficial, sem executar o instalador/migracoes.
    $ddl = Get-Content -LiteralPath (Join-Path $context.Root 'database\PharmaFindDB.sql') -Raw -Encoding UTF8
    $tables = [regex]::Matches($ddl, '(?s)CREATE TABLE (\w+)\((.*?)\) ENGINE=InnoDB')
    if ($tables.Count -ne 4) { throw 'DDL oficial nao reconhecido. Atualize a sondagem de compatibilidade antes de iniciar.' }
    foreach ($table in $tables) {
        $name = $table.Groups[1].Value
        $body = $table.Groups[2].Value
        $meta = Invoke-MySqlRead "SELECT ENGINE,TABLE_COLLATION FROM information_schema.TABLES WHERE TABLE_SCHEMA='pharmafind_demo' AND UPPER(TABLE_NAME)='$name';"
        if ($meta -ine "InnoDB`tutf8mb4_unicode_ci") { throw "Esquema incompativel: tabela $name/engine/collation. Consulte database/README.md; nenhuma migracao foi aplicada." }
        $columns = Invoke-MySqlRead "SELECT UPPER(COLUMN_NAME),IF(COLUMN_TYPE='int(11)','int',LOWER(COLUMN_TYPE)),IS_NULLABLE,COALESCE(COLLATION_NAME,'-') FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='pharmafind_demo' AND UPPER(TABLE_NAME)='$name';"
        foreach ($column in [regex]::Matches($body, '(?m)^\s+(\w+) (INT|VARCHAR\(\d+\)|DECIMAL\(\d+,\d+\)|BOOLEAN|TIMESTAMP|TIME|DATE)([^\r\n]*)')) {
            $columnName = $column.Groups[1].Value
            $type = $column.Groups[2].Value.ToLowerInvariant()
            if ($type -eq 'boolean') { $type = 'tinyint(1)' }
            $nullable = if ($column.Groups[3].Value -match 'NOT NULL|AUTO_INCREMENT') { 'NO' } else { 'YES' }
            $collation = if ($type.StartsWith('varchar')) { 'utf8mb4_unicode_ci' } else { '-' }
            if (($columns -split '\r?\n') -inotcontains "$columnName`t$type`t$nullable`t$collation") { throw "Esquema incompativel: $name.$columnName. Consulte database/README.md; dados preservados." }
        }
        $indexes = Invoke-MySqlRead "SELECT INDEX_NAME,NON_UNIQUE,GROUP_CONCAT(UPPER(COLUMN_NAME) ORDER BY SEQ_IN_INDEX),SUM(SUB_PART IS NOT NULL) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='pharmafind_demo' AND UPPER(TABLE_NAME)='$name' GROUP BY INDEX_NAME,NON_UNIQUE;"
        $expectedIndexes = @([regex]::Matches($body, 'CONSTRAINT (\w+) UNIQUE\s*\(([^)]+)\)'))
        foreach ($index in $expectedIndexes) {
            $line = $index.Groups[1].Value + "`t0`t" + ($index.Groups[2].Value -replace '\s','') + "`t0"
            if (($indexes -split '\r?\n') -inotcontains $line) { throw "Esquema incompativel: indice $($index.Groups[1].Value). Dados preservados." }
        }
        $pk = [regex]::Match($body, 'PRIMARY KEY\(([^)]+)\)').Groups[1].Value
        if (($indexes -split '\r?\n') -inotcontains "PRIMARY`t0`t$pk`t0") { throw "Esquema incompativel: chave primaria de $name." }
        $checks = Invoke-MySqlRead "SELECT t.CONSTRAINT_NAME,t.ENFORCED,c.CHECK_CLAUSE FROM information_schema.TABLE_CONSTRAINTS t JOIN information_schema.CHECK_CONSTRAINTS c ON c.CONSTRAINT_SCHEMA=t.CONSTRAINT_SCHEMA AND c.CONSTRAINT_NAME=t.CONSTRAINT_NAME WHERE t.CONSTRAINT_SCHEMA='pharmafind_demo' AND UPPER(t.TABLE_NAME)='$name' AND t.CONSTRAINT_TYPE='CHECK';"
        foreach ($check in [regex]::Matches($body, '(?m)CONSTRAINT (\w+) CHECK \((.+)\)')) {
            $actualCheck = @($checks -split '\r?\n' | Where-Object { ($_ -split "`t")[0] -ieq $check.Groups[1].Value })
            $expectedExpression = $check.Groups[2].Value -replace '[\s`()]+|_utf8mb4',''
            if ($actualCheck.Count -ne 1) { throw "Esquema incompativel: restricao $($check.Groups[1].Value). Dados preservados." }
            $parts = $actualCheck[0] -split "`t",3
            $actualExpression = $parts[2].Replace("\'", "'") -replace '[\s`()]+|_utf8mb4',''
            if ($parts[1] -ne 'YES' -or $actualExpression -ine $expectedExpression) { throw "Esquema incompativel: expressao de $($check.Groups[1].Value). Dados preservados." }
        }
        $fks = Invoke-MySqlRead "SELECT CONSTRAINT_NAME,UPPER(COLUMN_NAME),UPPER(REFERENCED_TABLE_NAME),UPPER(REFERENCED_COLUMN_NAME) FROM information_schema.KEY_COLUMN_USAGE WHERE CONSTRAINT_SCHEMA='pharmafind_demo' AND UPPER(TABLE_NAME)='$name' AND REFERENCED_TABLE_NAME IS NOT NULL;"
        foreach ($fk in [regex]::Matches($body, 'CONSTRAINT (\w+) FOREIGN KEY\((\w+)\) REFERENCES (\w+)\((\w+)\)')) {
            $line = ($fk.Groups[1..4] | ForEach-Object { $_.Value }) -join "`t"
            if (($fks -split '\r?\n') -inotcontains $line) { throw "Esquema incompativel: relacionamento $($fk.Groups[1].Value)." }
        }
    }
    # Comprova acesso efetivo a todas as colunas, mesmo com tabelas vazias.
    $null = Invoke-MySqlRead 'SELECT * FROM MEDICAMENTO LIMIT 0; SELECT * FROM FARMACIA LIMIT 0; SELECT * FROM MEDICAMENTO_FARMACIA LIMIT 0; SELECT * FROM HISTORICO_PRECO LIMIT 0;' -Database
}

function Ensure-MySqlRunning {
    $services = @(Get-CimInstance Win32_Service -ErrorAction Stop | Where-Object { $_.PathName -match 'mysqld(?:\.exe)?' })
    if ($MySqlService) {
        $services = @($services | Where-Object { $_.Name -eq $MySqlService })
        if ($services.Count -ne 1) { throw 'Servico MySQL informado nao encontrado ou nao aponta para mysqld.' }
    } else {
        $serverPath = Join-Path (Split-Path -Parent $mysql) 'mysqld.exe'
        $services = @($services | Where-Object { $_.PathName.IndexOf($serverPath, [StringComparison]::OrdinalIgnoreCase) -ge 0 })
    }
    foreach ($service in $services) { Write-Host "Servico MySQL: $($service.Name) / $($service.State)." }
    if (Test-PharmaFindPort $MySqlPort) { return }
    if ($services.Count -ne 1 -or ($MySqlPort -ne 3306 -and -not $MySqlService)) {
        throw "MySQL nao responde em 127.0.0.1:$MySqlPort. Inicie a instancia correta ou informe -MySqlService (sem iniciar outro servidor por engano)."
    }
    $service = $services[0]
    if ($service.State -eq 'Running') { throw "Servico $($service.Name) ativo, mas porta $MySqlPort indisponivel. Confira a configuracao do MySQL." }
    if ($service.Name -notmatch '^[A-Za-z0-9_.-]+$') { throw 'Nome de servico nao suportado; inicie-o manualmente.' }
    if ((Read-Host "Iniciar somente o servico $($service.Name) com autorizacao administrativa? [s/N]") -ine 's') { throw 'Inicio do servico cancelado.' }
    $command = "`$ErrorActionPreference='Stop'; try { Start-Service -Name '$($service.Name)'; exit 0 } catch { exit 1 }"
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
    try {
        $elevated = Start-Process -FilePath (Join-Path $PSHOME 'powershell.exe') -ArgumentList @('-NoProfile','-EncodedCommand',$encoded) -Verb RunAs -WindowStyle Hidden -PassThru
        try {
            if (-not $elevated.WaitForExit(30000)) { throw 'Tempo limite ao iniciar servico; confira services.msc.' }
            if ($elevated.ExitCode -ne 0) { throw 'Windows nao iniciou o servico.' }
        } finally { $elevated.Dispose() }
    } catch { throw 'Nao foi possivel iniciar o servico (UAC cancelado, permissao ou falha). Inicie o MySQL em services.msc e tente novamente.' }
    $deadline = [DateTime]::UtcNow.AddSeconds(30)
    while (-not (Test-PharmaFindPort $MySqlPort)) {
        if ([DateTime]::UtcNow -ge $deadline) { throw 'Servico iniciado, mas MySQL nao abriu a porta em 30 segundos.' }
        Start-Sleep -Milliseconds 300
    }
}

$context = Get-PharmaFindContext
$lock = $null
$state = $null
$started = $false
$children = @()
try {
    $lock = Enter-PharmaFindLock $context
    Write-Host "PharmaFind: $($context.Root)"
    $state = Read-PharmaFindState $context
    if ($state) {
        $live = @()
        foreach ($entry in $state.Processes) {
            $process = Get-PharmaFindProcess $state $entry
            if ($process) { $live += $entry.Role; $process.Dispose() }
        }
        if ($live.Count) {
            $backendEntry = $state.Processes | Where-Object { $_.Role -eq 'backend' } | Select-Object -First 1
            $frontendEntry = $state.Processes | Where-Object { $_.Role -eq 'frontend' } | Select-Object -First 1
            if ($live.Count -eq 2 -and ($live -contains 'backend') -and ($live -contains 'frontend') -and
                (Test-PharmaFindListener 8080 $backendEntry.Id) -and (Test-PharmaFindListener 5501 $frontendEntry.Id) -and (Test-PharmaFindApi)) {
                Write-Host 'PharmaFind ja esta ativo. Nenhum processo duplicado.' -ForegroundColor Green
                if (-not $NoBrowser) { Start-Process 'http://127.0.0.1:5501/consulta.html' }
                return
            }
            throw 'Execucao anterior incompleta ou indisponivel. Execute .\Parar-PharmaFind.ps1 antes de tentar novamente.'
        }
        Remove-Item -LiteralPath $context.State
        Write-Host 'Registro antigo removido: os processos ja estavam encerrados.'
    }
    Write-Host '[1/6] Verificando Java 21, Maven, Python e MySQL...'
    $java = if ($JavaHome) { Resolve-Tool (Join-Path $JavaHome 'bin\java.exe') 'java.exe' } else { Resolve-Tool '' 'java.exe' }
    $jdk = Split-Path -Parent (Split-Path -Parent $java)
    $javac = Resolve-Tool (Join-Path $jdk 'bin\javac.exe') 'javac.exe'
    foreach ($tool in @($java,$javac)) {
        $version = Invoke-LocalTool (New-PharmaFindStartInfo $tool @('-version') $context.Root)
        if ($version.Code -ne 0 -or ($version.Output + $version.ErrorText) -notmatch '(?:version\s+"|javac\s+)21\.') { throw 'Selecione um JDK Java 21 (java e javac), usando -JavaHome se necessario.' }
    }
    $maven = Resolve-Tool $MavenPath 'mvn.cmd'
    $python = Resolve-Tool $PythonPath 'python.exe'
    if ([IO.Path]::GetFileName($python) -ine 'python.exe') { throw 'Informe python.exe diretamente em -PythonPath; launchers como py.exe podem criar processos filhos sem registro.' }
    $version = Invoke-LocalTool (New-PharmaFindStartInfo $python @('-c','import sys; import http.server; assert sys.version_info >= (3, 7); print(sys.version)') $context.Root)
    if ($version.Code -ne 0 -or $version.Output -notmatch '^3\.') { throw 'Python 3.7+ com http.server nao disponivel.' }
    if (-not $MySqlPath) {
        $found = Get-Command mysql.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) { $MySqlPath = $found.Source }
        else {
            $candidates = @(Get-ChildItem -Path "$env:ProgramFiles\MySQL\MySQL Server*\bin\mysql.exe", "${env:ProgramFiles(x86)}\MySQL\MySQL Server*\bin\mysql.exe" -ErrorAction SilentlyContinue | Sort-Object FullName)
            if ($candidates.Count -gt 1) { Write-Host 'Mais de um cliente MySQL instalado; usando o primeiro caminho. Use -MySqlPath para escolher outra versao.' }
            if ($candidates.Count) { $MySqlPath = $candidates[0].FullName }
        }
    }
    $mysql = Resolve-Tool $MySqlPath 'mysql.exe'
    $version = Invoke-LocalTool (New-PharmaFindStartInfo $mysql @('--no-defaults','--version') $context.Root)
    if ($version.Code -ne 0 -or $version.Output -notmatch '(?i)mysql') { throw 'Cliente MySQL indisponivel.' }
    Ensure-MySqlRunning
    Write-Host '[2/6] Verificando credenciais e banco de demonstracao...'
    if (-not $Credential) { $Credential = Get-Credential -UserName 'pharmafind_app' -Message 'Conta MySQL para leitura de pharmafind_demo (preferir SELECT)' }
    if (-not $Credential) { throw 'Credenciais canceladas.' }
    $server = Invoke-MySqlRead 'SELECT VERSION();'
    if ($server -match 'MariaDB' -or $server -notmatch '^(\d+)\.(\d+)\.(\d+)' -or [version]$Matches[0] -lt [version]'8.0.16') { throw 'Servidor requer MySQL 8.0.16 ou superior.' }
    $exists = Invoke-MySqlRead "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='pharmafind_demo';"
    if ($exists -ne '1') {
        Write-Host "pharmafind_demo ausente ou sem visibilidade para esta conta em 127.0.0.1:$MySqlPort."
        if ((Read-Host 'Criar banco NOVO pelo inicializador oficial? Ele confirma ausencia como root e pedira sua senha duas vezes. [s/N]') -ine 's') { throw 'Criacao cancelada; nenhum banco foi alterado.' }
        # O CMD oficial pede a senha interativamente; nunca recebe segredo por argumento/arquivo.
        # '""' preserva o terceiro argumento vazio no encaminhamento nativo do PS 5.1.
        & (Join-Path $context.Root 'database\Inicializar-Demonstracao.cmd') $mysql '--criar' '""' "$MySqlPort"
        if ($LASTEXITCODE -ne 0) { throw 'Inicializador oficial falhou. Banco preservado para inspecao; nao reaplicar automaticamente.' }
        Write-Host 'Informe a conta de leitura preparada pela equipe. O script nao cria usuarios/permissoes.'
        $Credential = Get-Credential -UserName 'pharmafind_app' -Message 'Conta MySQL para leitura do novo pharmafind_demo'
        if (-not $Credential) { throw 'Credenciais canceladas; banco novo preservado.' }
    }
    Assert-MySqlSchema
    Write-Host 'Esquema compativel; verificacao somente de leitura.'
    foreach ($port in @(8080,5501)) {
        # Verifica listeners IPv4/IPv6 e todas as interfaces, sem encerrar o ocupante.
        if (@([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners() | Where-Object { $_.Port -eq $port }).Count) { throw "Porta $port ocupada. Encerre manualmente o programa conhecido ou outra copia do projeto." }
    }
    Write-Host '[3/6] Compilando o backend com Maven (primeira execucao pode baixar dependencias)...'
    if ($maven -match '["%!\r\n]') { throw 'Caminho do Maven contem caracteres nao suportados pelo cmd. Escolha outro caminho.' }
    $buildInfo = New-PharmaFindStartInfo $env:ComSpec @() (Join-Path $context.Root 'backend')
    $buildInfo.Arguments = '/d /s /c ""' + $maven + '" -B -ntp -DskipTests package"'
    $buildInfo.EnvironmentVariables['JAVA_HOME'] = $jdk
    $buildInfo.EnvironmentVariables['PATH'] = (Join-Path $jdk 'bin') + ';' + $buildInfo.EnvironmentVariables['PATH']
    $build = Invoke-LocalTool $buildInfo '' 600
    if ($build.Code -ne 0) { throw 'Build Maven falhou. Execute mvn -B -ntp -DskipTests package em backend/ para diagnosticar (README).' }
    $jar = Join-Path $context.Root 'backend\target\pharmafind-backend-0.0.1-SNAPSHOT.jar'
    if (-not (Test-Path -LiteralPath $jar)) { throw 'JAR esperado nao encontrado apos o build.' }
    $state = [pscustomobject]@{ Version = 1; Root = $context.Root; RunId = [guid]::NewGuid().ToString('N'); Processes = @() }
    $started = $true
    Write-Host '[4/6] Iniciando backend :8080 e aguardando consulta real da API...'
    $info = New-PharmaFindStartInfo $java @("-Dpharmafind.run=$($state.RunId)",'-jar',$jar,'--server.address=127.0.0.1','--server.port=8080','--logging.level.root=OFF','--spring.main.banner-mode=off') $context.Root
    $info.EnvironmentVariables['DB_URL'] = "jdbc:mysql://127.0.0.1:$MySqlPort/pharmafind_demo?connectTimeout=3000&socketTimeout=5000"
    $info.EnvironmentVariables['DB_USERNAME'] = $Credential.UserName
    $info.EnvironmentVariables['DB_PASSWORD'] = $Credential.GetNetworkCredential().Password
    try { $backend = Start-PharmaFindChild $context $state 'backend' $info; $children += $backend }
    finally { $info.EnvironmentVariables.Remove('DB_PASSWORD'); $Credential = $null }
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    while (-not (Test-PharmaFindApi)) {
        if ($backend.HasExited) { throw "Backend encerrou antes de responder (codigo $($backend.ExitCode)). Confira o procedimento manual no README." }
        if ([DateTime]::UtcNow -ge $deadline) { throw "API nao respondeu corretamente em $TimeoutSeconds segundos. Confira banco, permissoes e procedimento manual no README." }
        Start-Sleep -Milliseconds 400
    }
    if (-not (Test-PharmaFindListener 8080 $backend.Id)) { throw 'A porta 8080 nao pertence ao backend iniciado. Ocupante preservado.' }
    Write-Host '[5/6] Iniciando frontend HTTP :5501...'
    # http.server da biblioteca padrao, restrito a loopback e a frontend/.
    # Descartar stdout/stderr no proprio filho tambem apos o launcher terminar.
    $code = "import os,sys,runpy; sys.stdout=open(os.devnull,'w'); sys.stderr=open(os.devnull,'w'); sys.argv=['http.server','5501','--bind','127.0.0.1','--directory',sys.argv[1]]; runpy.run_module('http.server',run_name='__main__') # $($state.RunId)"
    $info = New-PharmaFindStartInfo $python @('-u','-c',$code,(Join-Path $context.Root 'frontend')) $context.Root
    $frontend = Start-PharmaFindChild $context $state 'frontend' $info
    $children += $frontend
    $deadline = [DateTime]::UtcNow.AddSeconds(10)
    do {
        if ($frontend.HasExited) { throw 'Servidor do frontend encerrou antes de responder.' }
        $ready = $false
        try { $page = Invoke-WebRequest 'http://127.0.0.1:5501/consulta.html' -UseBasicParsing -TimeoutSec 2; $ready = ($page.StatusCode -eq 200 -and $page.Content -match 'PharmaFind') } catch { }
        if (-not $ready) { Start-Sleep -Milliseconds 200 }
    } until ($ready -or [DateTime]::UtcNow -ge $deadline)
    if (-not $ready) { throw 'Frontend nao respondeu corretamente em 10 segundos.' }
    if (-not (Test-PharmaFindListener 5501 $frontend.Id)) { throw 'A porta 5501 nao pertence ao frontend iniciado. Ocupante preservado.' }
    # Confirma novamente a identidade dos dois processos apos as sondagens HTTP.
    foreach ($entry in $state.Processes) { $p = Get-PharmaFindProcess $state $entry; if (-not $p) { throw 'Processo encerrou durante a inicializacao.' }; $p.Dispose() }
    Write-Host '[6/6] PharmaFind pronto: http://127.0.0.1:5501/consulta.html' -ForegroundColor Green
    Write-Host "Registro sem credenciais: $($context.State)"
    Write-Host 'Para encerrar: .\Parar-PharmaFind.ps1 (MySQL sera preservado).'
    if (-not $NoBrowser) {
        try { Start-Process 'http://127.0.0.1:5501/consulta.html' } catch { Write-Warning 'Nao foi possivel abrir o navegador. Use a URL acima.' }
    }
} catch {
    if ($started -and $state) {
        try { Stop-PharmaFindProcesses $context $state } catch { Write-Warning $_.Exception.Message }
    }
    Write-Error $_.Exception.Message
    exit 1
} finally {
    $Credential = $null
    foreach ($child in $children) { $child.Dispose() }
    if ($lock) { $lock.ReleaseMutex(); $lock.Dispose() }
}
