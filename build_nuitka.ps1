[CmdletBinding()]
param(
    [string]$OutputDir = 'dist',
    [switch]$SkipUvSync,
    [switch]$AssumeYesForDownloads
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Push-Location $root
try {
    if (-not $SkipUvSync) {
        & uv sync --group build --no-dev
        if ($LASTEXITCODE -ne 0) { throw 'uv sync failed' }
    }

    $options = @(
        '--enable-plugin=tk-inter',
        '--include-package=yaml_studio',
        '--include-package-data=yaml_studio',
        "--output-dir=$OutputDir",
        '--output-filename=YAMLStudio',
        '--standalone'
    )
    if ($IsWindows) {
        $options += '--windows-console-mode=disable'
    }
    if ($AssumeYesForDownloads) {
        $options += '--assume-yes-for-downloads'
    }

    & uv run python -m nuitka @options launcher.py
    if ($LASTEXITCODE -ne 0) { throw 'Nuitka build failed' }
}
finally {
    Pop-Location
}
