$ErrorActionPreference = "Stop"
$rawPath = "C:\Users\Amelian\CodeBuddy\20260623101704\question_bank.txt"
$outPath = "C:\Users\Amelian\CodeBuddy\20260623101704\questions_data.js"

# Read all lines
$lines = [IO.File]::ReadAllLines($rawPath, [Text.Encoding]::UTF8)

# Clean: remove junk single-char lines and page numbers
$junk = @([char]0x6599, [char]0x8D44, [char]0x90E8, [char]0x5185, [char]0x4FA8, [char]0x4E2D)
$cleaned = New-Object System.Collections.ArrayList

for ($i = 0; $i -lt $lines.Count; $i++) {
    $t = $lines[$i].Trim()
    if ($t.Length -eq 0) { continue }
    if ($t -match '^-\s*\d+\s*-+\s*$') { continue }
    # Check if line is only junk chars
    $hasReal = $false
    foreach ($ch in $t.ToCharArray()) {
        if ($junk -notcontains $ch -and $ch -ne ' ') {
            $hasReal = $true
            break
        }
    }
    if (-not $hasReal) { continue }
    # Remove junk chars from line
    foreach ($jc in $junk) {
        $t = $t.Replace($jc.ToString(), '')
    }
    $t = $t.Trim()
    if ($t.Length -gt 0) {
        [void]$cleaned.Add($t)
    }
}

# Merge multi-line questions
$merged = New-Object System.Collections.ArrayList
$current = ""
foreach ($line in $cleaned) {
    if ($line -match '^\d+[.\uFF0E]') {
        if ($current.Length -gt 0) { [void]$merged.Add($current) }
        $current = $line
    } elseif ($line -match '^[A-E][.\uFF0E\s]') {
        if ($current.Length -gt 0) {
            $current += " " + $line
        } else {
            $current = $line
        }
    } else {
        if ($current.Length -gt 0) {
            $current += " " + $line
        } else {
            $current = $line
        }
    }
}
if ($current.Length -gt 0) { [void]$merged.Add($current) }

# Find section boundaries
$judgmentStart = -1
$singleStart = -1
$multipleStart = -1

for ($i = 0; $i -lt $merged.Count; $i++) {
    $l = $merged[$i]
    # Check for key markers using char codes
    if ($l -match '^\u7406\u8BBA\u77E5\u8BC6\u590D\u4E60\u9898' -or $l -match '\u5224\u65AD\u9898') {
        $judgmentStart = $i + 1
    }
    if ($l -match '^\u4E8C\u3001\u5355\u9879\u9009\u62E9\u9898') {
        $singleStart = $i + 1
    }
    if ($l -match '\u4E09\u3001\u591A\u9879\u9009\u62E9\u9898') {
        $multipleStart = $i + 1
    }
}

# Find answer section start
$answerStart = -1
for ($i = $multipleStart; $i -lt $merged.Count; $i++) {
    $l = $merged[$i]
    if ($l -match '^\d+[.\uFF0E]\s*[\u221A\u00D7]') {
        $answerStart = $i
        break
    }
}

# Parse judgment questions
$judgmentQs = @()
for ($i = $judgmentStart; $i -lt $singleStart - 1; $i++) {
    $l = $merged[$i]
    if ($l -match '^(\d+)[.\uFF0E]\s*(.+)') {
        $num = [int]$Matches[1]
        $text = $Matches[2] -replace '\s*[\uFF08\(]\s*[\uFF09\)]\s*$', ''
        $text = $text.Trim()
        $judgmentQs += @{num=$num; q=$text}
    }
}

# Parse single choice questions
$singleQs = @()
for ($i = $singleStart; $i -lt $multipleStart - 1; $i++) {
    $l = $merged[$i]
    if ($l -match '^(\d+)[.\uFF0E]\s*(.+)') {
        $num = [int]$Matches[1]
        $rest = $Matches[2]
        # Find first option
        $optIdx = -1
        if ($rest -match '\s+A[.\uFF0E]') {
            $optIdx = $rest.IndexOf("A.") 
            if ($optIdx -lt 0) { $optIdx = $rest.IndexOf("A") }
        }
        if ($optIdx -gt 0) {
            $qtext = $rest.Substring(0, $optIdx).Trim()
            $optsStr = $rest.Substring($optIdx)
        } else {
            $qtext = $rest.Trim()
            $optsStr = ""
        }
        $qtext = $qtext -replace '\s*[\uFF08\(]\s*[\uFF09\)]\s*$', ''
        $qtext = $qtext.Trim()
        
        # Parse options
        $options = @()
        $parts = $optsStr -split '(?=[A-E][.\uFF0E])'
        foreach ($p in $parts) {
            $p = $p.Trim()
            if ($p -match '^[A-E][.\uFF0E]' -and $p.Length -gt 2) {
                $options += $p
            }
        }
        $singleQs += @{num=$num; q=$qtext; opts=$options}
    }
}

# Parse multiple choice questions
$multiQs = @()
for ($i = $multipleStart; $i -lt $answerStart; $i++) {
    $l = $merged[$i]
    if ($l -match '^(\d+)[.\uFF0E]\s*(.+)') {
        $num = [int]$Matches[1]
        $rest = $Matches[2]
        $optIdx = -1
        if ($rest -match '\s+A[.\uFF0E]') {
            $optIdx = $rest.IndexOf("A.")
            if ($optIdx -lt 0) { $optIdx = $rest.IndexOf("A") }
        }
        if ($optIdx -gt 0) {
            $qtext = $rest.Substring(0, $optIdx).Trim()
            $optsStr = $rest.Substring($optIdx)
        } else {
            $qtext = $rest.Trim()
            $optsStr = ""
        }
        $qtext = $qtext -replace '\s*[\uFF08\(]\s*[\uFF09\)]\s*$', ''
        $qtext = $qtext.Trim()
        
        $options = @()
        $parts = $optsStr -split '(?=[A-E][.\uFF0E])'
        foreach ($p in $parts) {
            $p = $p.Trim()
            if ($p -match '^[A-E][.\uFF0E]' -and $p.Length -gt 2) {
                $options += $p
            }
        }
        $multiQs += @{num=$num; q=$qtext; opts=$options}
    }
}

# Parse answers - judgment
$jAnswers = @{}
$jAnswerText = ""
for ($i = $answerStart; $i -lt $merged.Count; $i++) {
    $l = $merged[$i]
    if ($l -match '\u5355\u9879\u9009\u62E9\u9898\u7B54\u6848') { break }
    if ($l -match '\u4E8C\u3001.*\u7B54\u6848') { break }
    $jAnswerText += " " + $l
}

$jMatches = [regex]::Matches($jAnswerText, '(\d+)\s*[.\uFF0E]?\s*([\u221A\u00D7])')
foreach ($m in $jMatches) {
    $num = [int]$m.Groups[1].Value
    $mark = $m.Groups[2].Value
    $jAnswers[$num] = if ($mark -eq [char]0x221A) { "true" } else { "false" }
}

# Parse answers - single choice
$sAnswerStart = -1
for ($i = $answerStart; $i -lt $merged.Count; $i++) {
    $l = $merged[$i]
    if ($l -match '\u5355\u9879\u9009\u62E9\u9898\u7B54\u6848') {
        $sAnswerStart = $i
        break
    }
    if ($l -match '\u4E8C\u3001.*\u7B54\u6848') {
        $sAnswerStart = $i
        break
    }
}

$sAnswerText = ""
for ($i = $sAnswerStart; $i -lt $merged.Count; $i++) {
    $l = $merged[$i]
    if ($l -match '\u591A\u9879.*\u7B54\u6848') { break }
    if ($l -match '\u4E09\u3001.*\u7B54\u6848') { break }
    $sAnswerText += " " + $l
}

$sAnswers = @{}
$sMatches = [regex]::Matches($sAnswerText, '(\d+)\s*[.\uFF0E]?\s*([A-E])')
foreach ($m in $sMatches) {
    $num = [int]$m.Groups[1].Value
    $letter = $m.Groups[2].Value
    $sAnswers[$num] = $letter
}

# Parse answers - multiple choice
$mAnswerStart = -1
for ($i = $sAnswerStart; $i -lt $merged.Count; $i++) {
    $l = $merged[$i]
    if ($l -match '\u591A\u9879.*\u7B54\u6848') {
        $mAnswerStart = $i
        break
    }
    if ($l -match '\u4E09\u3001.*\u7B54\u6848') {
        $mAnswerStart = $i
        break
    }
}

$mAnswerText = ""
for ($i = $mAnswerStart; $i -lt $merged.Count; $i++) {
    $l = $merged[$i]
    $mAnswerText += " " + $l
}

$mAnswers = @{}
$mMatches = [regex]::Matches($mAnswerText, '(\d+)\s*[.\uFF0E]?\s*([A-E]+)')
foreach ($m in $mMatches) {
    $num = [int]$m.Groups[1].Value
    $letters = $m.Groups[2].Value
    $mAnswers[$num] = $letters
}

# Build JS output
$jsLines = New-Object System.Collections.ArrayList
[void]$jsLines.Add("// Auto-generated question bank")
[void]$jsLines.Add("const QUESTION_BANK = [")

$qid = 1

# Judgment questions
foreach ($q in $judgmentQs) {
    $ans = $jAnswers[$q.num]
    if ($ans -eq $null) { continue }
    $escapedQ = $q.q -replace '\\', '\\' -replace "'", "\'" -replace '"', '\"'
    [void]$jsLines.Add("  {id:$qid,part:'Part3',type:'judgment',question:`"$escapedQ`",options:[],answer:$ans,explanation:''},")
    $qid++
}

# Single choice questions
foreach ($q in $singleQs) {
    $ans = $sAnswers[$q.num]
    if ($ans -eq $null) { continue }
    $escapedQ = $q.q -replace '\\', '\\' -replace "'", "\'" -replace '"', '\"'
    $optsArr = "[" + ($q.opts | ForEach-Object { "`"$($_ -replace '\\', '\\' -replace "'", "\'" -replace '"', '\"')`"" }) -join "," + "]"
    [void]$jsLines.Add("  {id:$qid,part:'Part1',type:'single',question:`"$escapedQ`",options:$optsArr,answer:'$ans',explanation:''},")
    $qid++
}

# Multiple choice questions
foreach ($q in $multiQs) {
    $ans = $mAnswers[$q.num]
    if ($ans -eq $null) { continue }
    $escapedQ = $q.q -replace '\\', '\\' -replace "'", "\'" -replace '"', '\"'
    $optsArr = "[" + ($q.opts | ForEach-Object { "`"$($_ -replace '\\', '\\' -replace "'", "\'" -replace '"', '\"')`"" }) -join "," + "]"
    $ansArr = "[" + (($ans.ToCharArray() | ForEach-Object { "'$_'" }) -join ",") + "]"
    [void]$jsLines.Add("  {id:$qid,part:'Part2',type:'multiple',question:`"$escapedQ`",options:$optsArr,answer:$ansArr,explanation:''},")
    $qid++
}

[void]$jsLines.Add("];")
[void]$jsLines.Add("")
[void]$jsLines.Add("// Stats")
[void]$jsLines.Add("// Total questions: " + ($qid - 1))
[void]$jsLines.Add("// Judgment: " + $jAnswers.Count + " | Single: " + $sAnswers.Count + " | Multiple: " + $mAnswers.Count)

[IO.File]::WriteAllLines($outPath, $jsLines, [Text.Encoding]::UTF8)
Write-Output ("Generated questions_data.js with " + ($qid - 1) + " questions")
Write-Output ("Judgment: " + $jAnswers.Count + ", Single: " + $sAnswers.Count + ", Multiple: " + $mAnswers.Count)
