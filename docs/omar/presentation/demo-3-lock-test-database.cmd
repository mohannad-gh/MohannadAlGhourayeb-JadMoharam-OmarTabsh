@echo off
REM Omar Tabsh demo - lock the TEST copy of the Threat Intelligence database for 60 s (HTTP 503 demo)
REM The test instance (port 15104) has its own volume; the normal demo data is never touched.
cd /d C:\Users\User\omar435
docker compose -f compose.omar.yaml -f compose.omar-faults.yaml --profile faults up -d --wait threat-intelligence-fault
docker compose -f compose.omar.yaml -f compose.omar-faults.yaml --profile faults run --rm -d db-fault lock /threats/threat_intelligence.sqlite 60
echo.
echo Test database LOCKED for 60 seconds.
echo Now send in Postman: Omar Tabsh - TI - 503 Service Unavailable - database locked (fault instance)
pause
