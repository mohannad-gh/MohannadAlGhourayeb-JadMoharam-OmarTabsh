@echo off
REM Omar Tabsh demo - start everything before the presentation
cd /d C:\Users\User\omar435
docker compose -f compose.omar.yaml up -d --wait
docker compose -f compose.omar.yaml ps
pause
