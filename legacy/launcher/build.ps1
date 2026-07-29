$vcvars = "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
# 使用脚本所在目录，保证项目迁移后仍可正常编译
$launcherDir = $PSScriptRoot

$tempBat = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), "build_launcher.bat")
$batContent = @"
@echo off
call "$vcvars" >nul
cd /d "$launcherDir"
cl /EHsc /O2 /DUNICODE /D_UNICODE /utf-8 launcher.cpp user32.lib shell32.lib advapi32.lib ws2_32.lib comctl32.lib gdi32.lib /link /SUBSYSTEM:WINDOWS resource.res /OUT:DesktopPetLauncher.exe
"@
[System.IO.File]::WriteAllText($tempBat, $batContent, [System.Text.Encoding]::ASCII)

Start-Process -FilePath $tempBat -NoNewWindow -Wait

Remove-Item $tempBat -ErrorAction SilentlyContinue
