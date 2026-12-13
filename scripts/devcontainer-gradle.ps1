[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string[]]$GradleArgs
)

$ErrorActionPreference = "Stop"

if ($GradleArgs.Count -eq 0) {
    throw "Pass one or more Gradle arguments with -GradleArgs."
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$devcontainer = Get-Command devcontainer -ErrorAction SilentlyContinue
$prefixArgs = @()

if ($null -ne $devcontainer) {
    $executable = $devcontainer.Source
} else {
    $extensionRoots = @(
        (Join-Path $HOME ".vscode\extensions"),
        (Join-Path $HOME ".vscode-insiders\extensions")
    ) | Where-Object { Test-Path $_ }

    $cliScript = $null
    foreach ($extensionRoot in $extensionRoots) {
        $extensions = Get-ChildItem $extensionRoot -Directory -Filter "ms-vscode-remote.remote-containers-*" |
            Sort-Object LastWriteTime -Descending
        foreach ($extension in $extensions) {
            $candidates = @(
                (Join-Path $extension.FullName "dev-containers-user-cli\dist\spec-node\devContainersSpecCLI.js"),
                (Join-Path $extension.FullName "dist\spec-node\devContainersSpecCLI.js")
            )
            $cliScript = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
            if ($null -ne $cliScript) {
                break
            }
        }
        if ($null -ne $cliScript) {
            break
        }
    }

    if ($null -eq $cliScript) {
        throw "Dev Containers CLI not found. Install the VS Code Dev Containers extension or add devcontainer to PATH."
    }

    $node = Get-Command node -ErrorAction Stop
    $executable = $node.Source
    $prefixArgs = @($cliScript)
}

$quotedArgs = $GradleArgs | ForEach-Object { "'" + $_.Replace("'", "'\''") + "'" }
$shellCommand = "./gradlew " + ($quotedArgs -join " ")
$arguments = @($prefixArgs) + @("exec", "--workspace-folder", $repoRoot, "sh", "-lc", $shellCommand)

& $executable @arguments
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
