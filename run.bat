@echo off
if "%~1"=="" (
    py -m src.cli -i tests\examples\example1.conf
) else (
    py -m src.cli -i %*
)
pause