@echo off
REM Omar Tabsh demo - make the Threat Intelligence upstream unavailable (circuit breaker demo)
cd /d C:\Users\User\omar435
docker compose -f compose.omar.yaml stop threat-intelligence
docker compose -f compose.omar.yaml ps threat-intelligence security-reports
pause
