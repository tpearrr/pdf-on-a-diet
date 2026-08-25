' Avvio silenzioso di "PDF on a Diet" su Windows: nessuna finestra di console.
'
' Fai doppio clic su questo file (o crea un collegamento sul Desktop).
' I percorsi sono relativi alla cartella dello script, quindi il progetto puo'
' essere spostato o clonato in qualsiasi posizione.

Option Explicit

Dim oFSO, oShell, projectDir, pythonw, mainPy

Set oFSO = CreateObject("Scripting.FileSystemObject")
Set oShell = CreateObject("WScript.Shell")

projectDir = oFSO.GetParentFolderName(WScript.ScriptFullName)
pythonw = oFSO.BuildPath(projectDir, ".venv\Scripts\pythonw.exe")
mainPy = oFSO.BuildPath(projectDir, "main.py")

' Se non esiste un ambiente virtuale locale, ricadiamo sul Python di sistema.
If Not oFSO.FileExists(pythonw) Then
    pythonw = "pythonw.exe"
End If

If Not oFSO.FileExists(mainPy) Then
    MsgBox "main.py non trovato in:" & vbCrLf & projectDir, 16, "PDF on a Diet"
    WScript.Quit 1
End If

oShell.CurrentDirectory = projectDir
' 0 = finestra nascosta, False = non attendere la terminazione.
oShell.Run """" & pythonw & """ """ & mainPy & """", 0, False
