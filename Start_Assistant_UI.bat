@echo off
title Document Intelligence Studio (100%% Offline)
set PATH=C:\Users\MZA\.conda\envs\doc_qa_env;C:\Users\MZA\.conda\envs\doc_qa_env\Library\bin;C:\Users\MZA\.conda\envs\doc_qa_env\Scripts;%PATH%
set HF_HUB_OFFLINE=1
set TRANSFORMERS_OFFLINE=1
set HF_HUB_DISABLE_XET=1
set STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
set NO_PROXY=localhost,127.0.0.1
cd /d "%~dp0"

netstat -ano | findstr ":8501 " | findstr "LISTENING" >nul
if %errorlevel%==0 (
    echo Assistant UI is already running! Opening browser...
    start "" "http://127.0.0.1:8501"
    exit /b 0
)

echo Starting 100%% Offline Document Assistant UI on http://127.0.0.1:8501 ...
python -m streamlit run app.py --server.port 8501 --browser.gatherUsageStats false
pause
