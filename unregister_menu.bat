@echo off
chcp 65001 >nul
reg delete "HKEY_CLASSES_ROOT\*\shell\FormalFileNamer" /f
echo 右键菜单已卸载。
pause
