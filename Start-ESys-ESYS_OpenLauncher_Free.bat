@echo off
rem Starts E-Sys with ESYS_OpenLauncher_Free labels, using the paths saved in ESYS_OpenLauncher_Free (config.json).
rem This is the only way our labelling runs: E-Sys started any other way is untouched.
python "%~dp0ocm\esys.py" launch
if errorlevel 1 pause
