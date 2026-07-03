$lines = Get-Content 'C:\Users\Amelian\CodeBuddy\20260623101704\exam_questions_raw.txt' -Encoding UTF8
Write-Host "Total lines: $($lines.Count)"
for ($i = 0; $i -lt [Math]::Min(20, $lines.Count); $i++) {
    Write-Host "$($i+1): $($lines[$i])"
}
