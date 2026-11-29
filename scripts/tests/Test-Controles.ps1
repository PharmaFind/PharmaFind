#requires -Version 5.1
# Testes controlados da decisao de elevar apenas Start-Service, sem tocar em servicos.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
. (Join-Path $root 'scripts\PharmaFind.Local.ps1')
$tokens = $null
$errors = $null
$ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $root 'Iniciar-PharmaFind.ps1'), [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw 'Erro de sintaxe no inicializador' }
$function = $ast.Find({ param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'Ensure-MySqlRunning' }, $true)
. ([scriptblock]::Create($function.Extent.Text))

$mysql = 'C:\MySQL-controlado\bin\mysql.exe'
$MySqlPort = 3306
$MySqlService = 'PF44_CONTROLADO'
$script:ServiceState = 'Stopped'
$script:Answer = 's'
$script:Denied = $false
$script:Requests = 0
$script:PortProbes = 0
$script:AlwaysClosed = $false
$script:Total = 0

function Get-CimInstance {
    param($ClassName)
    if ($ClassName -ne 'Win32_Service') { throw 'Classe fora do teste controlado' }
    [pscustomobject]@{ Name = 'PF44_CONTROLADO'; PathName = 'C:\MySQL-controlado\bin\mysqld.exe'; State = $script:ServiceState }
}
function Read-Host { param($Prompt) return $script:Answer }
function Test-PharmaFindPort {
    param($Port)
    $script:PortProbes++
    return (-not $script:AlwaysClosed -and $script:PortProbes -gt 1)
}
function Start-Process {
    param($FilePath, $ArgumentList, $Verb, $WindowStyle, [switch]$PassThru)
    $script:Requests++
    if ($Verb -ne 'RunAs' -or $WindowStyle -ne 'Hidden' -or $FilePath -ne (Join-Path $PSHOME 'powershell.exe')) { throw 'Elevacao fora do contrato' }
    $command = [Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($ArgumentList[-1]))
    if ($command -cne "`$ErrorActionPreference='Stop'; try { Start-Service -Name 'PF44_CONTROLADO'; exit 0 } catch { exit 1 }") { throw 'Comando elevado inesperado' }
    if ($script:Denied) { throw 'UAC cancelado no teste controlado' }
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = Join-Path $PSHOME 'powershell.exe'
    $info.Arguments = '-NoProfile -Command exit 0'
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    return [Diagnostics.Process]::Start($info)
}
function Assert-Control([bool]$Condition, [string]$Name) {
    if (-not $Condition) { throw "FALHOU: $Name" }
    $script:Total++
    Write-Host "OK: $Name"
}

Ensure-MySqlRunning
Assert-Control ($script:Requests -eq 1) 'Servico parado: consentimento encaminha exclusivamente Start-Service ao UAC (controlado)'

$script:PortProbes = 0
$script:Answer = 'n'
$caught = $false
try { Ensure-MySqlRunning } catch { $caught = $_.Exception.Message -match 'cancelado' }
Assert-Control ($caught -and $script:Requests -eq 1) 'Recusa de consentimento nao solicita elevacao'

$script:PortProbes = 0
$script:Answer = 's'
$script:Denied = $true
$caught = $false
try { Ensure-MySqlRunning } catch { $caught = $_.Exception.Message -match 'UAC cancelado' }
Assert-Control ($caught -and $script:Requests -eq 2) 'Cancelamento UAC tratado sem iniciar backend/frontend'

$script:PortProbes = 0
$script:ServiceState = 'Running'
$script:AlwaysClosed = $true
$caught = $false
try { Ensure-MySqlRunning } catch { $caught = $_.Exception.Message -match 'porta 3306 indisponivel' }
Assert-Control ($caught -and $script:Requests -eq 2) 'Servico ativo sem porta nao inicia outro servidor'

$script:PortProbes = 0
$script:ServiceState = 'Stopped'
$MySqlService = ''
$MySqlPort = 55999
$caught = $false
try { Ensure-MySqlRunning } catch { $caught = $_.Exception.Message -match 'MySQL nao responde' }
Assert-Control ($caught -and $script:Requests -eq 2) 'Porta alternativa sem servico explicito nao inicia instancia desconhecida'

Write-Host "$script:Total controles aprovados. SCM e interface UAC reais nao foram alterados."
