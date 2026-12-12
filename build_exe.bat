@echo off
REM Construit PrismViz.exe sous Windows (Python 3.11+ requis, accEgs PyPI).
REM IMPORTANT : construisez depuis un chemin COURT (ex. C:\PrismViz). Un chemin
REM tres profond fait echouer pip (limite Windows des 260 caracteres).
REM Lancez depuis ce dossier : build_exe.bat  ->  resultat dans dist\PrismViz.exe
cd /d "%~dp0"
python -m venv .buildvenv || goto :err
call .buildvenv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r prismviz\requirements.txt pyinstaller || goto :err
pyinstaller --noconfirm --onefile --windowed --name PrismViz ^
  --collect-all pyqtgraph ^
  main.py || goto :err
echo.
echo OK: dist\PrismViz.exe
goto :eof
:err
echo Build echoue.
exit /b 1
