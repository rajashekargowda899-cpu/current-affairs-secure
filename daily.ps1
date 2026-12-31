Set-Location $PSScriptRoot
$env:PYTHONUTF8="1"
Get-Content run.ps1 | Where-Object { $_ -like '$env:*' } | ForEach-Object { Invoke-Expression $_ }
.\.venv\Scripts\python.exe collect.py *>> daily.log
.\.venv\Scripts\python.exe daily.py *>> daily.log