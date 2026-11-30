#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$MySqlPath = $env:PHARMAFIND_MYSQL_PATH,
    [ValidateRange(1,65535)][int]$MySqlPort = 3306,
    [Management.Automation.PSCredential]$Credential
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $root 'scripts\PharmaFind.Local.ps1')
if (-not $MySqlPath) {
    $command = Get-Command mysql.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $command) { throw 'Informe -MySqlPath para mysql.exe.' }
    $MySqlPath = $command.Source
}
if (-not (Test-Path -LiteralPath $MySqlPath -PathType Leaf)) { throw 'mysql.exe ausente.' }
if (-not $Credential) { $Credential = Get-Credential -Message 'MySQL local: aplicar U09 em pharmafind_demo existente' }
if (-not $Credential) { throw 'Atualizacao cancelada.' }
$sql = (Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'migrations\004-imagem-medicamento.sql')) + "`n" +
    (Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'seeds\historico-imagens.sql'))
$arguments = @('--no-defaults','--protocol=TCP','--host=127.0.0.1',"--port=$MySqlPort",
    "--user=$($Credential.UserName)",'--connect-timeout=5','--default-character-set=utf8mb4','--batch','--skip-force','pharmafind_demo')
$info = New-PharmaFindStartInfo $MySqlPath $arguments $root
$info.RedirectStandardInput = $true
$info.RedirectStandardOutput = $true
$info.RedirectStandardError = $true
$info.EnvironmentVariables['MYSQL_TEST_LOGIN_FILE'] = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N') + '.no-login')
$info.EnvironmentVariables['MYSQL_PWD'] = $Credential.GetNetworkCredential().Password
$process = New-Object Diagnostics.Process
$process.StartInfo = $info
try {
    Write-Host "Aplicando U09 em pharmafind_demo, 127.0.0.1:$MySqlPort. Nenhum banco sera criado ou removido."
    $null = $process.Start()
    $info.EnvironmentVariables.Remove('MYSQL_PWD')
    $outTask = $process.StandardOutput.ReadToEndAsync()
    $errTask = $process.StandardError.ReadToEndAsync()
    $bytes = [Text.Encoding]::UTF8.GetBytes($sql)
    $process.StandardInput.BaseStream.Write($bytes,0,$bytes.Length)
    $process.StandardInput.Close()
    if (-not $process.WaitForExit(60000)) { $process.Kill(); $process.WaitForExit(); throw 'Tempo limite. Confira o banco antes de repetir.' }
    if ($process.ExitCode -ne 0) { throw 'U09 nao aplicada integralmente: acesso, esquema ou conflito de dados. DDL 004 pode ter sido aplicado; a carga conflitante e revertida ao fechar a conexao. Dados existentes preservados. Consulte database/README.md. Detalhes SQL/credenciais nao sao reproduzidos.' }
    Write-Host 'U09 aplicada: referencias locais de imagens e historico ficticio das 13 ofertas. Execute Iniciar-PharmaFind.ps1.'
} finally { $info.EnvironmentVariables.Remove('MYSQL_PWD'); $process.Dispose() }
