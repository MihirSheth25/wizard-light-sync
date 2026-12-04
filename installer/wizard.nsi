; WiZard installer. Build with NSIS 3:  makensis /DVERSION=1.3.0 installer\wizard.nsi
; Expects the built app in dist\WiZard.exe and the license files in release\ (see README, Build a standalone .exe).
; Installs for the current user only, so Windows does not ask for administrator rights.

Unicode true
!ifndef VERSION
  !define VERSION "1.3.0"
!endif
!define APP "WiZard"
!define PUBLISHER "Mihir Sheth"
!define URL "https://github.com/MihirSheth25/wizard-light-sync"
!define UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}"

Name "${APP}"
OutFile "..\WiZard-Setup-${VERSION}.exe"
InstallDir "$LOCALAPPDATA\Programs\${APP}"
InstallDirRegKey HKCU "${UNINST_KEY}" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "${APP} ${VERSION}"

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APP}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "FileDescription" "${APP} Setup"
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "LegalCopyright" "Copyright (c) 2026 ${PUBLISHER}. MIT License."

!include "MUI2.nsh"
!define MUI_ICON "..\wiz.ico"
!define MUI_UNICON "..\wiz.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEFINISHPAGE_BITMAP "sidebar.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "sidebar.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "header.bmp"
!define MUI_WELCOMEPAGE_TITLE "Install ${APP} ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "${APP} syncs your WiZ smart bulbs to your screen or your music, and controls them without the phone app.$\r$\n$\r$\nIt installs for your Windows account only, so no administrator rights are needed. If ${APP} is running, Setup closes it first and your lights return to the Cozy scene.$\r$\n$\r$\nYour lights, rooms, schedules and settings are kept.$\r$\n$\r$\nClick Next to continue."
!define MUI_COMPONENTSPAGE_NODESC
!define MUI_FINISHPAGE_RUN "$INSTDIR\WiZard.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open ${APP} now"
!define MUI_FINISHPAGE_LINK "Project page and help"
!define MUI_FINISHPAGE_LINK_LOCATION "${URL}"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; Ask a running WiZard to exit the normal way (lights back to Cozy), then make sure it is gone before
; files are replaced. It sends "quit" to the port WiZard listens on, which is what WiZard.exe --quit does,
; so Setup does not need a second copy of the app. Versions without that message are closed by taskkill.
!macro CloseRunning
  nsExec::Exec `powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "try { $$c = New-Object Net.Sockets.TcpClient('127.0.0.1', 38917); $$c.GetStream().Write([byte[]](113,117,105,116), 0, 4); $$c.Close() } catch {}; for ($$i = 0; $$i -lt 60; $$i++) { if (-not (Get-Process -Name WiZard -ErrorAction SilentlyContinue)) { break }; Start-Sleep -Milliseconds 100 }"`
  Pop $0
  nsExec::Exec 'taskkill /IM WiZard.exe /F'
  Pop $0
!macroend

; Windows keeps an exe locked for a moment after its process ends, so wait until the old file can be
; removed (up to 10 seconds) before copying the new one over it.
!macro WaitForFile FILE ID
  StrCpy $1 0
  wait_${ID}:
    IfFileExists "${FILE}" 0 free_${ID}
    ClearErrors
    Delete "${FILE}"
    IfErrors 0 free_${ID}
    IntOp $1 $1 + 1
    IntCmp $1 50 free_${ID}
    Sleep 200
    Goto wait_${ID}
  free_${ID}:
!macroend

Section "${APP}" SecApp
  SectionIn RO
  !insertmacro CloseRunning
  !insertmacro WaitForFile "$INSTDIR\WiZard.exe" inst

  SetOutPath "$INSTDIR"
  File "..\dist\WiZard.exe"
  File /oname=LICENSE.txt "..\release\LICENSE"
  File "..\release\THIRD_PARTY_NOTICES.md"
  SetOutPath "$INSTDIR\licenses"
  File "..\release\licenses\*"
  SetOutPath "$INSTDIR"

  CreateShortcut "$SMPROGRAMS\${APP}.lnk" "$INSTDIR\WiZard.exe" "" "$INSTDIR\WiZard.exe" 0
  WriteUninstaller "$INSTDIR\Uninstall ${APP}.exe"

  WriteRegStr HKCU "${UNINST_KEY}" "DisplayName" "${APP}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINST_KEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKCU "${UNINST_KEY}" "URLInfoAbout" "${URL}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayIcon" "$INSTDIR\WiZard.exe"
  WriteRegStr HKCU "${UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_KEY}" "UninstallString" '"$INSTDIR\Uninstall ${APP}.exe"'
  WriteRegStr HKCU "${UNINST_KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall ${APP}.exe" /S'
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoRepair" 1
  SectionGetSize ${SecApp} $0
  WriteRegDWORD HKCU "${UNINST_KEY}" "EstimatedSize" $0
SectionEnd

Section "Desktop shortcut" SecDesktop
  CreateShortcut "$DESKTOP\${APP}.lnk" "$INSTDIR\WiZard.exe" "" "$INSTDIR\WiZard.exe" 0
SectionEnd

Section "Uninstall"
  !insertmacro CloseRunning
  !insertmacro WaitForFile "$INSTDIR\WiZard.exe" uninst
  Delete "$INSTDIR\LICENSE.txt"
  Delete "$INSTDIR\THIRD_PARTY_NOTICES.md"
  RMDir /r "$INSTDIR\licenses"
  Delete "$INSTDIR\Uninstall ${APP}.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${APP}.lnk"
  Delete "$DESKTOP\${APP}.lnk"
  Delete "$SMSTARTUP\WiZard.vbs"          ; the "Open at Windows sign-in" entry, if it was turned on
  DeleteRegKey HKCU "${UNINST_KEY}"
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Also delete your ${APP} settings?$\r$\n$\r$\nThis removes your lights, rooms, schedules and presets. Choose No to keep them for a later install." /SD IDNO IDNO keep
    RMDir /r "$APPDATA\WiZard"
  keep:
SectionEnd
