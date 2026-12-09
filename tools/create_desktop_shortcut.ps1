# Create a machine-local shortcut. The target is a GUI executable, so no console opens.
[CmdletBinding()]
param([string]$DestinationDirectory = [Environment]::GetFolderPath('DesktopDirectory'))
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$python = @('.venv-cuda\Scripts\pythonw.exe', '.venv\Scripts\pythonw.exe', '..\.venv-desktop\Scripts\pythonw.exe') |
    ForEach-Object { Join-Path $root $_ } |
    Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
    Select-Object -First 1
if (-not $python) { throw 'Prepare a desktop Python environment before creating the shortcut.' }
$target = (Get-Item -LiteralPath $python).FullName
$entry = (Get-Item -LiteralPath (Join-Path $root 'ui.py')).FullName
$icon = (Get-Item -LiteralPath (Join-Path $root 'desktop\assets\kanana-notes.ico')).FullName
$folder = (Get-Item -LiteralPath $DestinationDirectory).FullName
$link = Join-Path $folder 'Kanana Document Notes.lnk'
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
if ((Test-Path -LiteralPath $link) -and ($shortcut.WorkingDirectory -ne $root -or $shortcut.Arguments -ne ('-B "' + $entry + '"'))) {
    throw "An unrelated shortcut already exists at $link. No changes were made."
}
$shortcut.TargetPath = $target
$shortcut.Arguments = '-B "' + $entry + '"'
$shortcut.WorkingDirectory = $root
$shortcut.IconLocation = $icon + ',0'
$shortcut.Description = 'Open Kanana Document Notes'
$shortcut.WindowStyle = 1
$shortcut.Save()
Write-Output $link
