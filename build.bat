@echo off
setlocal

REM Build onedir package with PyInstaller spec
pyinstaller --noconfirm --clean HiddenLedger.spec

endlocal
