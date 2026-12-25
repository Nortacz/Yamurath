@echo off
rem Spusti hotovou hru ze slozky Hra. Kdyz jeste neni postavena (Tools\postav_hru.ps1), spusti ji pres nainstalovany Unreal Engine.
if exist "%~dp0Hra\Windows\Game.exe" (
  start "" "%~dp0Hra\Windows\Game.exe"
) else (
  start "" "E:\GAMES\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Yamurath.uproject" -game -dx11 -fullscreen
)
