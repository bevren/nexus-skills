@echo off
setlocal
echo Stopping wweb-mcp WhatsApp server...
for %%I in ("%~dp0..\runtime\wwebjs_auth") do set "WWEB_AUTH_DIR=%%~fI"
powershell -NoProfile -Command "$auth = [regex]::Escape($env:WWEB_AUTH_DIR); Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match $auth -and $_.CommandLine -notmatch 'Get-CimInstance' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
echo Done.
