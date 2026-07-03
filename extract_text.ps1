$xml = [IO.File]::ReadAllText('C:\Users\Amelian\CodeBuddy\20260623101704\document.xml', [Text.Encoding]::UTF8)
# Extract all paragraphs and concatenate text nodes inside each
$paras = [regex]::Matches($xml, '<w:p[^>]*>(.*?)</w:p>', [System.Text.RegularExpressions.RegexOptions]::Singleline)
$lines = @()
foreach ($para in $paras) {
    $texts = [regex]::Matches($para.Groups[1].Value, '<w:t[^>]*>(.*?)</w:t>', [System.Text.RegularExpressions.RegexOptions]::Singleline)
    $txt = ''
    foreach ($t in $texts) {
        $txt += $t.Groups[1].Value
    }
    $trimmed = $txt.Trim()
    if ($trimmed) { $lines += $trimmed }
}
$lines -join "`r`n" | Set-Content -Encoding UTF8 'C:\Users\Amelian\CodeBuddy\20260623101704\exam_questions_raw.txt'
Write-Host "Lines: $($lines.Count)"
