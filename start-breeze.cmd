@echo off
setlocal
cd /d "%~dp0"
set "BREEZE=Llama-Breeze2-8B-Instruct-Text.i1-Q4_K_M.gguf"
if not exist "%BREEZE%" (
  echo Missing %BREEZE%. See README.md for the separate download.
  pause
  exit /b 1
)
call "%~dp0start-tw.cmd" --breeze "%BREEZE%" --port 18089 %*
