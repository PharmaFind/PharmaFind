# Funcoes compartilhadas pelos dois comandos locais (Windows PowerShell 5.1).
Set-StrictMode -Version 2.0

function Get-PharmaFindContext {
    $root = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot)).TrimEnd('\')
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $key = ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($root.ToLowerInvariant())))).Replace('-', '').Substring(0,24) }
    finally { $sha.Dispose() }
    $directory = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) "PharmaFind\$key"
    [pscustomobject]@{ Root = $root; Directory = $directory; State = (Join-Path $directory 'run.json'); Mutex = "Local\PharmaFind-$key" }
}

function Enter-PharmaFindLock($Context) {
    $mutex = New-Object Threading.Mutex($false, $Context.Mutex)
    try {
        try { $acquired = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $acquired = $true }
        if (-not $acquired) { throw 'Outra inicializacao/encerramento desta copia esta em andamento.' }
        return $mutex
    } catch { $mutex.Dispose(); throw }
}

function Read-PharmaFindState($Context) {
    if (-not (Test-Path -LiteralPath $Context.State)) { return $null }
    try {
        $state = Get-Content -LiteralPath $Context.State -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($state.Version -ne 1 -or $state.Root -ne $Context.Root -or $state.RunId -notmatch '^[a-f0-9]{32}$') { throw 'Formato invalido' }
        if (@($state.Processes).Count -gt 2) { throw 'Quantidade invalida' }
        foreach ($entry in $state.Processes) {
            if ($entry.Role -notin @('backend','frontend') -or $entry.Id -le 0 -or -not $entry.CreatedUtc -or -not $entry.Executable -or -not $entry.CommandLine) { throw 'Identidade incompleta' }
        }
        return $state
    } catch { throw "Registro ilegivel/invalido: $($Context.State). Nenhum processo foi encerrado. Inspecione e renomeie esse arquivo para continuar." }
}

function Save-PharmaFindState($Context, $State) {
    [IO.Directory]::CreateDirectory($Context.Directory) | Out-Null
    $temporary = Join-Path $Context.Directory ($State.RunId + '.tmp')
    try {
        [IO.File]::WriteAllText($temporary, ($State | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
        Move-Item -LiteralPath $temporary -Destination $Context.State -Force
    } finally { if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary } }
}

function Get-PharmaFindProcess($State, $Entry) {
    $process = Get-Process -Id $Entry.Id -ErrorAction SilentlyContinue
    if (-not $process) { return $null }
    try {
        # Abre e mantem o handle: a identidade nao se reduz a um PID reutilizavel.
        $null = $process.Handle
        $actual = Get-CimInstance Win32_Process -Filter "ProcessId=$($Entry.Id)" -ErrorAction Stop
        $expectedName = if ($Entry.Role -eq 'backend') { 'java.exe' } else { 'python.exe' }
        if (-not $actual -or $process.StartTime.ToUniversalTime().ToString('o') -ne $Entry.CreatedUtc -or
            $actual.ExecutablePath -ne $Entry.Executable -or $actual.CommandLine -cne $Entry.CommandLine -or
            [IO.Path]::GetFileName($Entry.Executable) -ine $expectedName -or
            -not $actual.CommandLine.Contains($State.RunId)) {
            throw 'Identidade divergente'
        }
        return $process
    } catch {
        $process.Dispose()
        throw "Identidade do PID $($Entry.Id) nao confirmada; processo preservado. Registro: $($Entry.Role)."
    }
}

function Stop-PharmaFindProcesses($Context, $State) {
    $pending = @()
    foreach ($entry in @($State.Processes | Sort-Object Role -Descending)) {
        $process = $null
        try {
            $process = Get-PharmaFindProcess $State $entry
            if ($process) {
                $process.Kill()
                if (-not $process.WaitForExit(10000)) { throw 'Tempo de encerramento esgotado' }
                Write-Host "Encerrado: $($entry.Role) (PID $($entry.Id))."
            } else { Write-Host "Ja encerrado: $($entry.Role) (PID $($entry.Id))." }
        } catch { Write-Warning $_.Exception.Message; $pending += $entry }
        finally { if ($process) { $process.Dispose() } }
    }
    $State.Processes = @($pending)
    if ($pending.Count) {
        Save-PharmaFindState $Context $State
        throw "Ha registros cuja identidade nao foi confirmada. Processos preservados; inspecione $($Context.State)."
    }
    if (Test-Path -LiteralPath $Context.State) { Remove-Item -LiteralPath $Context.State }
}

function ConvertTo-PharmaFindArgument([string]$Value) {
    # Quoting Win32/CommandLineToArgvW; nunca usar para cmd.exe ou segredos.
    '"' + ([regex]::Replace(([regex]::Replace($Value, '(\\*)"', '$1$1\"')), '(\\+)$', '$1$1')) + '"'
}

function New-PharmaFindStartInfo([string]$Executable, [string[]]$Arguments, [string]$Directory) {
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $Executable
    $info.Arguments = ($Arguments | ForEach-Object { ConvertTo-PharmaFindArgument $_ }) -join ' '
    $info.WorkingDirectory = $Directory
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    # Nao herdar conexoes, flags de teste/debug ou opcoes que possam registrar segredos.
    foreach ($key in @($info.EnvironmentVariables.Keys)) {
        if ($key -match '^(DB_|SPRING_|LOGGING_|MYSQL_)|^(JAVA_TOOL_OPTIONS|JDK_JAVA_OPTIONS|_JAVA_OPTIONS|CLASSPATH|MAVEN_OPTS|DEBUG)$') {
            $info.EnvironmentVariables.Remove($key)
        }
    }
    return $info
}

function Start-PharmaFindChild($Context, $State, [string]$Role, $Info) {
    # Saida descartada em memoria. Nao persistir logs de processos com credenciais.
    $Info.RedirectStandardOutput = $true
    $Info.RedirectStandardError = $true
    $process = New-Object Diagnostics.Process
    $process.StartInfo = $Info
    $created = $false
    try {
        if (-not $process.Start()) { throw 'Processo nao iniciado' }
        $created = $true
        $process.BeginOutputReadLine()
        $process.BeginErrorReadLine()
        $null = $process.Handle
        $actual = Get-CimInstance Win32_Process -Filter "ProcessId=$($process.Id)" -ErrorAction Stop
        if (-not $actual -or -not $actual.ExecutablePath -or -not $actual.CommandLine) { throw 'Processo terminou antes do registro' }
        $entry = [pscustomobject]@{ Role = $Role; Id = $process.Id; CreatedUtc = $process.StartTime.ToUniversalTime().ToString('o'); Executable = $actual.ExecutablePath; CommandLine = $actual.CommandLine }
        $State.Processes = @($State.Processes) + @($entry)
        Save-PharmaFindState $Context $State
        return $process
    } catch {
        # Ainda possuimos o handle retornado por Start; nao procurar processos por nome.
        if ($created -and -not $process.HasExited) { $process.Kill(); $process.WaitForExit() }
        $process.Dispose()
        throw
    }
}

function Test-PharmaFindApi {
    try {
        $result = Invoke-RestMethod -Uri 'http://127.0.0.1:8080/api/v1/medicamentos?termo=Dipi' -TimeoutSec 2 -ErrorAction Stop
        return ($result.termo -eq 'Dipi' -and $null -ne $result.quantidade -and $null -ne $result.medicamentos -and
            @($result.medicamentos).Count -eq $result.quantidade)
    } catch { return $false }
}

function Test-PharmaFindPort([int]$Port) {
    $client = New-Object Net.Sockets.TcpClient
    try {
        $task = $client.ConnectAsync('127.0.0.1', $Port)
        if (-not $task.Wait(800)) { return $false }
        return $client.Connected
    } catch { return $false } finally { $client.Dispose() }
}

function Test-PharmaFindListener([int]$Port, [int]$ProcessId) {
    # Nao aceitar resposta de um ocupante que ganhou a porta depois do preflight.
    $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
    return ($listeners.Count -gt 0 -and @($listeners | Where-Object { $_.OwningProcess -ne $ProcessId }).Count -eq 0)
}
