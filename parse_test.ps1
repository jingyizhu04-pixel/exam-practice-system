$raw = [IO.File]::ReadAllLines('C:\Users\Amelian\CodeBuddy\20260623101704\exam_questions_raw.txt', [Text.Encoding]::UTF8)
$cleaned = @()
$junk = @('料','资','部','内','侨','中')
foreach ($line in $raw) {
    $t = $line.Trim()
    if ($t -eq '') { continue }
    if ($t -match '^-\s*\d+\s*-+\s*$') { continue }
    $hasContent = $false
    foreach ($c in $t.ToCharArray()) {
        if ($junk -notcontains $c.ToString()) { $hasContent = $true; break }
    }
    if (-not $hasContent) { continue }
    $cleaned += $t
}
$merged = @()
foreach ($line in $cleaned) {
    if ($line -match '^\d+[\.\uFF0E]') {
        $merged += $line
    } else {
        if ($merged.Count -gt 0) {
            $merged[$merged.Count-1] += ' ' + $line
        } else {
            $merged += $line
        }
    }
}
[IO.File]::WriteAllLines('C:\Users\Amelian\CodeBuddy\20260623101704\questions_cleaned.txt', $merged, [Text.Encoding]::UTF8)
Write-Host ('Merged lines: ' + $merged.Count)

