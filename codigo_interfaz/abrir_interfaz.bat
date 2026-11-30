@echo off
rem Abre la interfaz de la proyección del costo de energía en el navegador.
rem Para cerrarla, cierra esta ventana.
cd /d "%~dp0"
set PY=python
if exist "%USERPROFILE%\anaconda3\python.exe" set PY="%USERPROFILE%\anaconda3\python.exe"
echo Abriendo la interfaz en el navegador (http://localhost:8501)...
echo Para cerrarla, cierra esta ventana.
%PY% -m streamlit run app_proyeccion.py
pause
