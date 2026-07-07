@echo off
REM Planifie le lancement quotidien a 7h00. A executer depuis le dossier du projet.
setlocal
set SCRIPT_DIR=%~dp0
echo === Planification tache Windows (7h00 chaque matin) ===
schtasks /create /tn "JobHunter" /tr "python \"%SCRIPT_DIR%main.py\"" /sc DAILY /st 07:00 /f
echo.
echo Tache creee : JobHunter - se lance a 7h00 chaque matin
echo Pour la supprimer : schtasks /delete /tn "JobHunter" /f
pause
