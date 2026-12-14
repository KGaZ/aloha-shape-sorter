$Repo = "KGaZ/aloha-shape-sorter"
$Dir = Join-Path $HOME "aloha-shape-sorter"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    irm https://astral.sh/uv/install.ps1 | iex
    $env:Path = "$HOME\.local\bin;$env:Path"
}
if (-not (Test-Path (Join-Path $Dir "pyproject.toml"))) {
    $zip = Join-Path $env:TEMP "aloha-shape-sorter.zip"
    $tmp = Join-Path $env:TEMP "aloha-shape-sorter"
    iwr "https://github.com/$Repo/archive/refs/heads/main.zip" -OutFile $zip
    Expand-Archive $zip $tmp -Force
    Move-Item (Join-Path $tmp "aloha-shape-sorter-main") $Dir
}
Set-Location $Dir
uv sync
uv run python -m sorter_sim.menu
