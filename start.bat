@echo off
rem Double-click to start the video editor. The first time it installs what it needs (a large download).
cd /d "%~dp0"

if not exist .venv\.ready (
  echo First-time setup: installing Python packages...
  rem MediaPipe needs Python 3.11 or 3.12; 3.13 does not work
  if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv 2>nul
  if not exist .venv\Scripts\python.exe py -3.11 -m venv .venv 2>nul
  if not exist .venv\Scripts\python.exe python -m venv .venv
  rem ultralytics is optional for this page and very large, so it is left out
  findstr /v /b ultralytics requirements.txt > .venv\requirements-web.txt
  .venv\Scripts\python.exe -m pip install -r .venv\requirements-web.txt || goto failed
  echo ok> .venv\.ready
)
if not exist node_modules\hyperframes (
  echo Installing graphics tools...
  call npm ci || goto failed
)
rem the person cut-out model; without it the effects behind the speaker are simply left out
if not exist models\modnet_photographic_portrait_matting.onnx .venv\Scripts\python.exe fetch_model.py modnet
.venv\Scripts\python.exe app.py --open
pause
exit /b

:failed
echo.
echo Setup did not finish. Copy the error above and send it for help.
pause
