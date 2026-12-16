param([Parameter(Mandatory=$true)][string]$InputDocx, [Parameter(Mandatory=$true)][string]$OutputPdf)
$ErrorActionPreference = 'Stop'
$word = $null
$doc = $null
try {
    $inputPath = (Resolve-Path -LiteralPath $InputDocx).Path
    $pdfPath = [System.IO.Path]::GetFullPath($OutputPdf)
    if (Test-Path -LiteralPath $pdfPath) { throw 'PDF output already exists.' }
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $doc = $word.Documents.Open($inputPath, $false, $true, $false)
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    $doc.ExportAsFixedFormat($pdfPath, 17)
    [PSCustomObject]@{Input=$inputPath; PDF=$pdfPath; Pages=$pages; Renderer='Microsoft Word'} | ConvertTo-Json -Compress
} finally {
    if ($null -ne $doc) { $doc.Close(0); [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc) }
    if ($null -ne $word) { $word.Quit(); [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) }
}
