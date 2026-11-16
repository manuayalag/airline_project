@echo off
rem STORMDESK live: starts the MCI recorder in its own window, then the app. Close the recorder window to stop it.
cd /d "%~dp0stormdesk"
start "STORMDESK live recorder" /min cmd /k python -m stormdesk.live.poller
echo Recorder started (minimised window). Starting the app... open the "MCI Live (real data)" page.
python -m streamlit run stormdesk/ui/app.py --server.port 8501
pause
