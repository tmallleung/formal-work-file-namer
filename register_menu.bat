@echo off
chcp 65001 >nul
set "EXE=%~dp0正式工作文件命名.exe"
if not exist "%EXE%" (
  set "EXE=%~dp0file_namer.exe"
)
if not exist "%EXE%" (
  echo 未找到 exe，请把本批处理与打包后的 exe 放在同一目录。
  pause
  exit /b
)
reg add "HKEY_CLASSES_ROOT\*\shell\FormalFileNamer" /ve /d "用 正式工作文件命名 重命名" /f
reg add "HKEY_CLASSES_ROOT\*\shell\FormalFileNamer\command" /ve /d "\"%EXE%\" \"%%1\"" /f
echo 右键菜单已注册。
pause
