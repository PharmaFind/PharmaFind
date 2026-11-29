#requires -Version 5.1
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'scripts\PharmaFind.Local.ps1')
$context = Get-PharmaFindContext
$lock = $null
try {
    $lock = Enter-PharmaFindLock $context
    $state = Read-PharmaFindState $context
    if ($state) { Stop-PharmaFindProcesses $context $state }
    else { Write-Host 'Nao ha processos registrados para esta copia do PharmaFind.' }
    Write-Host 'Encerramento concluido. MySQL e bancos preservados.' -ForegroundColor Green
} catch { Write-Error $_.Exception.Message; exit 1 }
finally { if ($lock) { $lock.ReleaseMutex(); $lock.Dispose() } }
