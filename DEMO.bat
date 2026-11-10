@echo off
cd /d "%~dp0stormdesk"
echo Starting STORMDESK... the browser opens in a few seconds.
python -m streamlit run stormdesk/ui/app.py --server.port 8501
pause
