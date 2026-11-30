param(
  [Parameter(Mandatory = $true)][string]$ProjectPath
)

$ErrorActionPreference = "Stop"
# content root of the game (.gds/project.json "contentRoot", asked at Q0; gds_paths.py): Assets\Game, an old Assets\_Game, or Assets
function Get-GdsContentRoot([string]$P) { $j = Join-Path $P ".gds\project.json"; if (Test-Path -LiteralPath $j) { try { $r = (Get-Content -Raw -LiteralPath $j | ConvertFrom-Json).contentRoot; if ($r -and $r.StartsWith("Assets")) { return ($r -replace '/', '\') } } catch {} }; if (Test-Path -LiteralPath (Join-Path $P "Assets\_Game")) { return "Assets\_Game" }; return "Assets\Game" }
$src = Join-Path $ProjectPath ".gds\art\exports"
if (-not (Test-Path -LiteralPath $src)) { $src = Join-Path $ProjectPath "art\exports" }   # old projects
$unity = Join-Path $ProjectPath ((Get-GdsContentRoot $ProjectPath) + "\Art")
$godot = Join-Path $ProjectPath "_game\art"
if (-not (Test-Path -LiteralPath $src)) {
  Write-Host "No art/exports"
  exit 0
}
$dest = $null
if (Test-Path -LiteralPath (Join-Path $ProjectPath "ProjectSettings")) {
  $dest = $unity
} elseif (Test-Path -LiteralPath (Join-Path $ProjectPath "project.godot")) {
  $dest = $godot
} else {
  Write-Host "Not a Unity/Godot project: $ProjectPath"
  exit 1
}
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Path (Join-Path $src "*") -Destination $dest -Recurse -Force
Write-Host "copied exports -> $dest"
