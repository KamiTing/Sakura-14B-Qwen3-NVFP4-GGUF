@echo off
setlocal
cd /d "%~dp0"
set "SERVER=llama-server.exe"
if exist "llama-cpp\llama-server.exe" set "SERVER=%CD%\llama-cpp\llama-server.exe"
set "MODEL=sakura-14b-v2-nvfp4-fp8attn-q8embd-tw.gguf"
if not exist "%MODEL%" if exist "%MODEL%.001" (
  python -X utf8 join_tw.py
  if errorlevel 1 goto fail
)
if exist "%MODEL%" (
  python -X utf8 -m sakura_tw serve --server "%SERVER%" %*
) else (
  if not exist "sakura-14b-v2-nvfp4-fp8attn-q8embd.gguf" (
    echo Missing Sakura model. See README.md.
    goto fail
  )
  python -X utf8 -m sakura_tw serve --server "%SERVER%" --external --model "sakura-14b-v2-nvfp4-fp8attn-q8embd.gguf" %*
)
if errorlevel 1 goto fail
exit /b 0
:fail
pause
exit /b 1
