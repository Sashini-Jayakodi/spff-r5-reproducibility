# Run in PowerShell from any directory. No repository writes or publication.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$work = Join-Path $root 'Task3_execution'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$evidence = Join-Path $root "local_evidence_$stamp"
New-Item -ItemType Directory -Path $evidence | Out-Null
$envdir = Join-Path $evidence 'venv'
$out = Join-Path $evidence 'main_results'
function Invoke-Logged([string]$exe,[string[]]$argv,[string]$name) {
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    # Native command stderr redirection must not turn diagnostic text into a terminating error.
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try { & $exe @argv 1> (Join-Path $evidence "$name.stdout.log") 2> (Join-Path $evidence "$name.stderr.log"); $code=$LASTEXITCODE }
    finally { $ErrorActionPreference=$old; $sw.Stop() }
    $code | Set-Content (Join-Path $evidence "$name.exit.txt")
    $sw.Elapsed.TotalSeconds | Set-Content (Join-Path $evidence "$name.seconds.txt")
    if ($code -ne 0) { throw "$name failed ($code). Keep evidence directory: $evidence" }
}
Push-Location $work
try {
    Invoke-Logged 'py' @('-3.13','-m','venv',$envdir) 'venv'
    $python=Join-Path $envdir 'Scripts\python.exe'
    Invoke-Logged $python @('--version') 'python'
    Invoke-Logged $python @('-m','pip','install','-r','requirements.txt') 'install'
    Invoke-Logged $python @('-m','pip','check') 'pip_check'
    Invoke-Logged $python @('-m','pip','freeze') 'pip_freeze'
    Invoke-Logged $python @('-m','unittest','discover','-s','tests','-v') 'regression'
    Invoke-Logged $python @('scripts/preflight.py') 'preflight'
    Invoke-Logged $python @('-u','scripts/run_task3.py','--authorization','authorization.json','--out',$out) 'main'
    Invoke-Logged $python @('scripts/verify_run.py',$out) 'verification'
    Write-Host 'PASS: frozen main run and structural/summary verification.'
} finally { Pop-Location; Write-Host "Evidence retained: $evidence (exclude venv when archiving)" }
