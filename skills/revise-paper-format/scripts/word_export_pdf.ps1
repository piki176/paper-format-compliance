[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InputPath,

    [Parameter(Mandatory = $true)]
    [string]$OutputPath,

    [ValidateSet('final', 'markup')]
    [string]$View = 'final',

    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$inputFile = (Resolve-Path -LiteralPath $InputPath).Path
$outputFile = [System.IO.Path]::GetFullPath($OutputPath)

if ([System.IO.Path]::GetExtension($inputFile) -notin @('.docx', '.docm')) {
    throw 'Input must be a DOCX or DOCM file.'
}
if ([System.IO.Path]::GetExtension($outputFile).ToLowerInvariant() -ne '.pdf') {
    throw 'OutputPath must end in .pdf.'
}
if ((Test-Path -LiteralPath $outputFile) -and -not $Force) {
    throw "Output already exists: $outputFile. Use -Force to replace this QA intermediate."
}

$outputDirectory = [System.IO.Path]::GetDirectoryName($outputFile)
if (-not [System.IO.Directory]::Exists($outputDirectory)) {
    [System.IO.Directory]::CreateDirectory($outputDirectory) | Out-Null
}

$word = $null
$document = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $document = $word.Documents.Open($inputFile, $false, $true, $false)

    $wdExportFormatPDF = 17
    $wdExportOptimizeForPrint = 0
    $wdExportAllDocument = 0
    $wdExportDocumentContent = 0
    $wdExportDocumentWithMarkup = 7
    $wdExportCreateHeadingBookmarks = 1
    $item = if ($View -eq 'markup') { $wdExportDocumentWithMarkup } else { $wdExportDocumentContent }

    $document.ExportAsFixedFormat(
        $outputFile,
        $wdExportFormatPDF,
        $false,
        $wdExportOptimizeForPrint,
        $wdExportAllDocument,
        1,
        999,
        $item,
        $true,
        $true,
        $wdExportCreateHeadingBookmarks,
        $true,
        $true,
        $false
    )
    if (-not (Test-Path -LiteralPath $outputFile)) {
        throw 'Microsoft Word returned without creating the PDF.'
    }
    Write-Output $outputFile
}
finally {
    if ($null -ne $document) {
        $document.Close($false)
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($document)
    }
    if ($null -ne $word) {
        $word.Quit()
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
