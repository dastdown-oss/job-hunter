@echo off
echo === Installation Job Hunter ===
pip install -r requirements.txt
playwright install chromium
echo.
echo === Installation terminee ===
echo.
echo Prochaines etapes :
echo   1. Copie .env.example vers .env et remplis tes cles / mot de passe d'app Gmail
echo   2. Copie profile.example.txt vers profile.txt et remplis ton profil
echo   3. Lance : python main.py
pause
