$ErrorActionPreference = "Stop"
$docPath = (Resolve-Path "bao_cao_so_sanh.docx").Path
$pdfPath = [System.IO.Path]::ChangeExtension($docPath, ".pdf")

$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    $doc = $word.Documents.Open($docPath)
    $wdFormatPDF = 17
    $doc.SaveAs([ref]$pdfPath, [ref]$wdFormatPDF)
    $pages = $doc.ComputeStatistics(2) # 2 = wdStatisticPages
    Write-Host "PDF exported successfully to: $pdfPath"
    Write-Host "Total pages rendered: $pages"
    $doc.Close([ref]$false)
} finally {
    $word.Quit()
}
