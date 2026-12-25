@echo off
title Document QA - JupyterLab (100%% Offline)
set PATH=C:\Users\MZA\.conda\envs\doc_qa_env;C:\Users\MZA\.conda\envs\doc_qa_env\Library\bin;C:\Users\MZA\.conda\envs\doc_qa_env\Scripts;%PATH%
set HF_HUB_OFFLINE=1
set TRANSFORMERS_OFFLINE=1
set HF_HUB_DISABLE_XET=1
cd /d "%~dp0"
echo Starting JupyterLab in doc_qa_env (100%% Offline)...
python -m jupyter lab
pause
