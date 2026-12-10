Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

viewerDir = fso.GetParentFolderName(WScript.ScriptFullName)
userProfile = shell.ExpandEnvironmentStrings("%USERPROFILE%")

pythonExe = userProfile & "\.audio_translator_venv\Scripts\pythonw.exe"
If Not fso.FileExists(pythonExe) Then
    pythonExe = "pythonw"
End If

scriptPath = viewerDir & "\session_viewer.py"
shell.CurrentDirectory = viewerDir
shell.Run """" & pythonExe & """ """ & scriptPath & """", 0, False
