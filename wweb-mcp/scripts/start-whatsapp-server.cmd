@echo off
setlocal
title WhatsApp MCP API Server (wweb-mcp) - keep this window open
for %%I in ("%~dp0..") do set "WWEB_SKILL_ROOT=%%~fI"
set "WWEB_AUTH_DIR=%WWEB_SKILL_ROOT%\runtime\wwebjs_auth"
set "WWEB_MAIN=%APPDATA%\npm\node_modules\wweb-mcp\dist\main.js"

if not exist "%WWEB_AUTH_DIR%" (
  echo Missing WhatsApp auth directory: %WWEB_AUTH_DIR%
  exit /b 1
)
if not exist "%WWEB_MAIN%" (
  echo Missing global wweb-mcp installation: %WWEB_MAIN%
  exit /b 1
)

cd /d "%WWEB_AUTH_DIR%"
"C:\Program Files\nodejs\node.exe" "%WWEB_MAIN%" -m whatsapp-api -s local -a "%WWEB_AUTH_DIR%" --log-level info
pause
