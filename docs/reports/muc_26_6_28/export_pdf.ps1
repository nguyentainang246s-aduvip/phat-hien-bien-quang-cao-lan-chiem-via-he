param([Parameter(Mandatory=$true)][string[]]$InputFiles)
$ErrorActionPreference="Stop"
$word=New-Object -ComObject Word.Application
try {
    $word.Visible=$false
    $word.DisplayAlerts=0
    $word.AutomationSecurity=3
    foreach($file in $InputFiles){
        $source=(Resolve-Path -LiteralPath $file).Path
        if ([IO.Path]::GetExtension($source) -ne '.docx'){throw 'Expected .docx'}
        $dest=[IO.Path]::ChangeExtension($source,'pdf')
        if (Test-Path -LiteralPath $dest){throw "Output exists $dest"}
        $doc=$word.Documents.Open($source,$false,$true,$false)
        try {
            $doc.Repaginate()
            $doc.ExportAsFixedFormat($dest,17)
            Write-Output "$dest · $($doc.ComputeStatistics(2)) pages"
        } finally {
            $doc.Close(0)
            [Runtime.InteropServices.Marshal]::ReleaseComObject($doc) | Out-Null
        }
    }
} finally {
    $word.Quit(0)
    [Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}