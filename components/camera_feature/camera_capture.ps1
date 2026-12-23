param(
    [Parameter(Mandatory = $true)][string]$PreviewPath,
    [Parameter(Mandatory = $true)][string]$CapturePath,
    [Parameter(Mandatory = $true)][string]$StatusPath,
    [Parameter(Mandatory = $true)][string]$StopPath,
    [Parameter(Mandatory = $true)][int]$AutoCaptureSeconds,
    [Parameter(Mandatory = $true)][int]$IntervalMilliseconds
)

$ErrorActionPreference = 'Stop'
$capture = $null

function Wait-WinRtAction($Action) {
    $actionType = [Windows.Foundation.IAsyncAction, Windows.Foundation, ContentType = WindowsRuntime]
    $method = [System.WindowsRuntimeSystemExtensions].GetMethod('AsTask', [type[]]@($actionType))
    $task = $method.Invoke($null, [object[]]@($Action))
    $task.GetAwaiter().GetResult()
}

function Save-CameraFrame($MediaCapture, $Encoding, $Path) {
    $memory = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]::new()
    try {
        Wait-WinRtAction ($MediaCapture.CapturePhotoToStreamAsync($Encoding, $memory))
        $memory.Seek(0)
        $photoInputStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($memory.GetInputStreamAt(0))
        $temporaryPath = "$Path.tmp"
        try {
            $output = [System.IO.File]::Create($temporaryPath)
            try { $photoInputStream.CopyTo($output) } finally { $output.Dispose() }
        } finally { $photoInputStream.Dispose() }
        Move-Item -LiteralPath $temporaryPath -Destination $Path -Force
    } finally {
        $memory.Dispose()
    }
}

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Media.Capture.MediaCapture, Windows.Media.Capture, ContentType = WindowsRuntime]
    $null = [Windows.Media.MediaProperties.ImageEncodingProperties, Windows.Media.MediaProperties, ContentType = WindowsRuntime]
    $capture = [Windows.Media.Capture.MediaCapture, Windows.Media.Capture, ContentType = WindowsRuntime]::new()
    $settings = [Windows.Media.Capture.MediaCaptureInitializationSettings, Windows.Media.Capture, ContentType = WindowsRuntime]::new()
    $settings.StreamingCaptureMode = [Windows.Media.Capture.StreamingCaptureMode]::Video
    Wait-WinRtAction ($capture.InitializeAsync($settings))

    $jpeg = [Windows.Media.MediaProperties.ImageEncodingProperties, Windows.Media.MediaProperties, ContentType = WindowsRuntime]::CreateJpeg()
    try { $jpeg.Width = 640; $jpeg.Height = 480 } catch { }
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    [System.IO.File]::WriteAllText($StatusPath, 'running')

    $photoSaved = $false
    while ($true) {
        if ([System.IO.File]::Exists($StopPath)) {
            [System.IO.File]::WriteAllText($StatusPath, 'stopped')
            break
        }
        Save-CameraFrame $capture $jpeg $PreviewPath
        if ($AutoCaptureSeconds -gt 0 -and -not $photoSaved -and
            $timer.Elapsed.TotalSeconds -ge $AutoCaptureSeconds) {
            $parent = [System.IO.Path]::GetDirectoryName($CapturePath)
            if (-not [System.IO.Directory]::Exists($parent)) {
                [System.IO.Directory]::CreateDirectory($parent) | Out-Null
            }
            Save-CameraFrame $capture $jpeg $CapturePath
            [System.IO.File]::WriteAllText($StatusPath, "saved|$CapturePath")
            $photoSaved = $true
        }
        Start-Sleep -Milliseconds $IntervalMilliseconds
    }
}
catch {
    [System.IO.File]::WriteAllText($StatusPath, "error|$($_.Exception.Message)")
}
finally {
    if ($capture) { $capture.Dispose() }
}
