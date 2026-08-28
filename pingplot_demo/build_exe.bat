@echo off
title Building PingPlotter Hybrid EXE
echo.
echo  Building standalone executable with PyInstaller...
echo.

pip install -r requirements.txt
pyinstaller --noconfirm --onefile --windowed ^
    --name "PingPlotterHybrid" ^
    --add-data "config.json;." ^
    --hidden-import=matplotlib ^
    --hidden-import=scapy ^
    pingplot.py

echo.
echo  Done! Look in the "dist" folder for PingPlotterHybrid.exe
echo.
pause
