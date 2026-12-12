@echo off
REM Lance le diagnostic PrismViz. Necessite Python 3.11+ et "requests" installes.
cd /d "%~dp0"
python diag.py
echo.
echo Diagnostic termine. Fichier : %USERPROFILE%\prismviz_diag.txt
pause
