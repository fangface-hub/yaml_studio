import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.mark.parametrize("assume_yes", [False, True])
def test_nuitka_download_approval_is_opt_in(assume_yes):
    pwsh = shutil.which("pwsh")
    if not pwsh:
        pytest.skip("PowerShell is required")

    script = Path(__file__).resolve().parents[1] / "build_nuitka.ps1"
    command = """
        function uv {
            ConvertTo-Json -InputObject @($args) -Compress
            $global:LASTEXITCODE = 0
        }
        if ($env:ASSUME_YES -eq 'True') {
            & $env:BUILD_SCRIPT -SkipUvSync -AssumeYesForDownloads
        } else {
            & $env:BUILD_SCRIPT -SkipUvSync
        }
    """
    result = subprocess.run(
        [pwsh, "-NoProfile", "-Command", command],
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, "BUILD_SCRIPT": str(script), "ASSUME_YES": str(assume_yes)},
    )
    arguments = json.loads(result.stdout)
    assert arguments[:3] == ["run", "python", "-m"]
    assert ("--assume-yes-for-downloads" in arguments) is assume_yes
