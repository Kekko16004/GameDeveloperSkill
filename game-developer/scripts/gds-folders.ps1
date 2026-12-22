# The folders of the game's content, for every PowerShell script of the skill (dot-source it: . "$PSScriptRoot\gds-folders.ps1").
# One source: .gds\project.json, written by `gds_paths.py content PROJECT --set ...` with the folders the owner chose.
#   contentMode "project"        each kind goes in ITS folder of "layout" (levels, materials, textures, meshes, scripts, ui, audio, prefabs, animations, vfx, data)
#   contentMode "game"|"legacy"  old projects: the fixed sub-folders those projects already have (Art\Materials, Animation, ...)
#   nothing recorded             an existing Assets\_Game or Assets\Game is kept; otherwise the project's own Assets folder. A Game folder is never created.
function Get-GdsProject([string]$P) {
  $j = Join-Path $P ".gds\project.json"
  if (-not (Test-Path -LiteralPath $j)) { $j = Join-Path (Join-Path $P ".gds") "project.json" }
  if (Test-Path -LiteralPath $j) { try { return (Get-Content -Raw -LiteralPath $j | ConvertFrom-Json) } catch { Write-Host "WARN .gds/project.json cannot be read: $_" } }
  return $null
}
function Get-GdsContentRoot([string]$P) {
  $d = Get-GdsProject $P
  if ($d -and $d.contentRoot -and "$($d.contentRoot)".StartsWith("Assets")) { return ("$($d.contentRoot)" -replace '/', '\') }
  foreach ($old in @("_Game", "Game")) { if (Test-Path -LiteralPath (Join-Path (Join-Path $P "Assets") $old)) { return "Assets\$old" } }
  return "Assets"
}
function Get-GdsFolder([string]$P, [string]$Kind) {
  $old = @{ levels = "Scenes"; materials = "Art\Materials"; textures = "Art\Textures"; meshes = "Art"; scripts = "Scripts"; ui = "UI"; audio = "Audio"; prefabs = "Prefabs"; animations = "Animation"; vfx = "Prefabs\VFX"; data = "Data" }
  $new = @{ levels = "Scenes"; materials = "Materials"; textures = "Textures"; meshes = "Meshes"; scripts = "Scripts"; ui = "UI"; audio = "Audio"; prefabs = "Prefabs"; animations = "Animations"; vfx = "VFX"; data = "Data" }
  if (-not $new.ContainsKey($Kind)) { throw "unknown kind of folder: $Kind" }
  $root = Get-GdsContentRoot $P
  $d = Get-GdsProject $P
  $mode = if ($d) { "$($d.contentMode)" } else { "" }
  if ($mode -eq "project" -and $d.layout -and $d.layout.$Kind) { return ("$($d.layout.$Kind)" -replace '/', '\') }
  if ($mode -in @("game", "legacy") -or $root -ne "Assets") { return "$root\$($old[$Kind])" }
  return "$root\$($new[$Kind])"
}
