@echo off
rem Opens the rules file in use: the one beside the server when this script sits
rem there, else the installed one, else the package's own.
set "RULES=%~dp0mcp-rules.md"
if exist "%~dp0tta-videoflow-mcp.exe" goto open
set "RULES=%USERPROFILE%\TTA-VideoFlow-MCP\mcp-rules.md"
if exist "%RULES%" goto open
set "RULES=%~dp0mcp-rules.md"
:open
echo %RULES%
start "" notepad "%RULES%"
