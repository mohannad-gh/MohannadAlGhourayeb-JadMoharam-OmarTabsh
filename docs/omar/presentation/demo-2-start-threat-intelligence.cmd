@echo off
REM Omar Tabsh demo - bring Threat Intelligence back (breaker recovers after 20 s)
cd /d C:\Users\User\omar435
docker compose -f compose.omar.yaml start threat-intelligence
docker compose -f compose.omar.yaml ps
pause
