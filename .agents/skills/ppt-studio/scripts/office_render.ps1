param([string]$Source, [string]$Destination, [switch]$Lecture)
$ErrorActionPreference = 'Stop'
$deck = $null
$powerpoint = $null
$officeMutex = [System.Threading.Mutex]::new($false, 'Local\PPTAtelier-Render')
$hasRenderLock = $false
$stage = 'queue'
try {
    try { $hasRenderLock = $officeMutex.WaitOne(150000) }
    catch [System.Threading.AbandonedMutexException] { $hasRenderLock = $true }
    if (-not $hasRenderLock) { throw 'PowerPoint 预览队列等待超时，请稍后重试' }
    # PowerPoint's shared COM server can still be releasing the preceding deck
    # immediately after another process has returned its rendering lock.
    for ($attempt = 1; $attempt -le 4; $attempt++) {
        try {
            $stage = 'connect'
            $powerpoint = New-Object -ComObject PowerPoint.Application
            $stage = 'open'
            $deck = $powerpoint.Presentations.Open($Source, -1, 0, 0)
            break
        } catch {
            if ($powerpoint) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($powerpoint) }
            $powerpoint = $null
            if ($attempt -eq 4) { throw }
            Start-Sleep -Milliseconds (450 * $attempt)
        }
    }
    $stage = 'export'
    $width = 1440
    $checks = @()
    $height = [int]($width * $deck.PageSetup.SlideHeight / $deck.PageSetup.SlideWidth)
    for ($index = 1; $index -le $deck.Slides.Count; $index++) {
        $output = Join-Path $Destination ("slide-{0}.png" -f $index)
        $slide = $deck.Slides.Item($index)
        $slide.Export($output, 'PNG', $width, $height)
        if ($Lecture) {
            foreach ($shape in $slide.Shapes) {
                if ($shape.HasTextFrame -and $shape.TextFrame.HasText) {
                    $range = $shape.TextFrame.TextRange
                    $checks += [pscustomobject]@{ page=$index; id=$shape.Id; x=$range.BoundLeft; y=$range.BoundTop;
                        w=$range.BoundWidth; h=$range.BoundHeight; lines=$range.Lines().Count; end=($shape.Top+$shape.Height) }
                }
            }
        }
    }
    if ($Lecture) {
        ConvertTo-Json -InputObject @($checks) -Depth 3 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $Destination 'text-bounds.json')
        try { $deck.SaveCopyAs((Join-Path $Destination 'presentation.pdf'),32) }
        catch { Write-Warning "Could not export the optional PDF." }
    }
} catch {
    $detail = $_.Exception
    while ($detail.InnerException) { $detail = $detail.InnerException }
    [Console]::Error.WriteLine(('PPT_RENDER {0} {1:X8}' -f $stage, $detail.HResult))
    throw
} finally {
    try {
        if ($deck) { $deck.Close() }
    } finally {
        if ($deck) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($deck) }
        if ($powerpoint) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($powerpoint) }
        [GC]::Collect()
        [GC]::WaitForPendingFinalizers()
        if ($hasRenderLock) { $officeMutex.ReleaseMutex() }
        $officeMutex.Dispose()
    }
}
