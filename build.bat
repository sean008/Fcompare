@echo off
cd /d "%~dp0"

echo ============================================
echo   File Hash Comparator - EXE Builder
echo ============================================
echo.

echo [1/3] Installing dependencies...
pip install pyinstaller tkinterdnd2 --quiet
if errorlevel 1 (
    echo ERROR: pip install failed. Make sure Python is installed.
    pause & exit /b 1
)

echo [2/3] Locating tkinterdnd2 data files...
python -c "import tkinterdnd2, os; open('_dnd_path.tmp','w').write(os.path.dirname(tkinterdnd2.__file__))"
if errorlevel 1 (
    echo ERROR: Could not locate tkinterdnd2.
    pause & exit /b 1
)
set /p DND2_PATH=<_dnd_path.tmp
del _dnd_path.tmp
echo     Found: %DND2_PATH%

echo [3/3] Building FileHashComparator.exe ...
pyinstaller --onefile --windowed ^
  --name FileHashComparator ^
  --add-data "%DND2_PATH%\tkdnd;tkinterdnd2\tkdnd" ^
  --hidden-import tkinterdnd2 ^
  --clean ^
  compare_files.py

if errorlevel 1 (
    echo.
    echo ERROR: Build failed. See output above.
    pause & exit /b 1
)

echo.
echo ============================================
echo   SUCCESS!
echo   Executable: dist\FileHashComparator.exe
echo ============================================
echo.
pause
