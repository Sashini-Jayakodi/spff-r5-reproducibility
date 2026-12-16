# Validate the publicly accessible frozen research commit in a fresh, temporary checkout.
# Does not alter or publish the GitHub repository. Use PowerShell on Windows with Git and Python 3.13.
$ErrorActionPreference = 'Stop'
$commit = '9fbbed4b4f3add12a2fb5b308a2a65af31226e67'
$repo = 'https://github.com/Sashini-Jayakodi/spff-r5-reproducibility.git'
$dest = Join-Path $env:TEMP ('spff-r5-independent-' + [guid]::NewGuid().ToString('N'))
$transcript = Join-Path $env:USERPROFILE ('SPFF-R5-clean-clone-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.log')
Start-Transcript -Path $transcript
Write-Host "Repository $repo"; Write-Host "Commit $commit"; Write-Host "Clone destination $dest"
try {
    git clone $repo $dest
    if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
    Push-Location $dest
    try {
        git checkout --detach $commit
        if ($LASTEXITCODE -ne 0) { throw 'Commit checkout failed' }
        $actual = (git rev-parse HEAD).Trim()
        if ($actual -ne $commit) { throw 'Commit mismatch' }
        py -3.13 -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.13 environment creation failed' }
        $py = Join-Path $dest '.venv\Scripts\python.exe'
        & $py --version
        & $py -m pip install -r requirements-lock.txt
        if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
        & $py -m pip freeze
        & $py -m pip check
        if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
        & $py verify_manifest.py
        if ($LASTEXITCODE -ne 0) { throw 'Manifest verification failed' }
        & $py quick_check.py --output local_outputs/fresh_quick
        if ($LASTEXITCODE -ne 0) { throw 'Quick check failed' }
        & $py run_supplement.py --output local_outputs/fresh_full
        if ($LASTEXITCODE -ne 0) { throw 'Supplement failed' }
        Write-Host "PASS: fresh-clone reproduction for $commit" -ForegroundColor Green
        Write-Host "Evidence: $dest\local_outputs\fresh_full\verification_summary.json"
    } finally { Pop-Location }
} finally {
    Stop-Transcript
    Write-Host "Transcript saved: $transcript"
    Write-Host "Clone retained at: $dest"
}
