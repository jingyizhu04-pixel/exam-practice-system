$rawPath = "C:\Users\Amelian\CodeBuddy\20260623101704\question_bank.txt"
$outPath = "C:\Users\Amelian\CodeBuddy\20260623101704\questions_data.js"

$lines = Get-Content $rawPath -Encoding UTF8

# ========== Phase 1: Clean junk single-char lines and inline junk chars ==========
$junkChars = @([char]0x6599, [char]0x8D44, [char]0x90E8, [char]0x5185, [char]0x4FA8, [char]0x4E2D)
$cleaned = New-Object System.Collections.ArrayList

for ($i = 0; $i -lt $lines.Count; $i++) {
    $t = $lines[$i].Trim()
    if ($t.Length -eq 0) { continue }
    if ($t -match '^-\s*\d+\s*-+\s*$') { continue }
    $hasReal = $false
    foreach ($ch in $t.ToCharArray()) {
        if ($junkChars -notcontains $ch -and $ch -ne ' ') {
            $hasReal = $true
            break
        }
    }
    if (-not $hasReal) { continue }
    # Only remove junk chars that appear as standalone chars (not part of words)
    # Better: just keep the line as-is for now, clean later
    [void]$cleaned.Add($t)
}

# ========== Phase 2: Merge multi-line questions ==========
$merged = New-Object System.Collections.ArrayList
$current = ""

foreach ($line in $cleaned) {
    # Check if this is a numbered item
    if ($line -match '^(\d+)[.\uFF0E]\s*(.*)') {
        if ($current.Length -gt 0) { [void]$merged.Add($current) }
        $current = $line
    }
    # Check if this is an option line
    elseif ($line -match '^[A-E][.\uFF0E]\s') {
        if ($current.Length -gt 0) {
            $current += " " + $line
        } else {
            $current = $line
        }
    }
    # Check if this is a section header or answer header
    elseif ($line -match '^[一二三四五六七八九十]、') {
        if ($current.Length -gt 0) { [void]$merged.Add($current) }
        $current = ""
        [void]$merged.Add("@@SECTION@@ " + $line)
    }
    else {
        if ($current.Length -gt 0) {
            $current += " " + $line
        } else {
            $current = $line
        }
    }
}
if ($current.Length -gt 0) { [void]$merged.Add($current) }

# ========== Phase 3: Classify merged lines ==========
# Types: "judgment_question", "single_question", "multiple_question", "judgment_answer", "single_answer", "multiple_answer", "section_header", "other"

$classified = @()
$state = "header"  # header, judgment_q, single_q, multiple_q, answer

for ($i = 0; $i -lt $merged.Count; $i++) {
    $l = $merged[$i]
    
    # Section headers
    if ($l -match '^@@SECTION@@') {
        $hdr = $l.Substring(11).Trim()
        if ($hdr -match '\u5224\u65AD\u9898' -or $hdr -match '\u5224\u65AD') {
            $state = "judgment_q"
            continue
        }
        if ($hdr -match '\u5355\u9879\u9009\u62E9\u9898' -or ($hdr -match '\u4E8C' -and $hdr -match '\u9009\u62E9')) {
            $state = "single_q"
            continue
        }
        if ($hdr -match '\u591A\u9879\u9009\u62E9\u9898' -or ($hdr -match '\u4E09' -and $hdr -match '\u9009\u62E9')) {
            $state = "multiple_q"
            continue
        }
        if ($hdr -match '\u7B54\u6848') {
            $state = "answer"
            continue
        }
        continue
    }
    
    # Check if it's a question or answer line
    if ($l -match '^\d+[.\uFF0E]') {
        # Check if it looks like an answer line (short, with check/cross marks or single letters)
        if ($l -match '[\u221A\u00D7]') {
            # Judgment answer
            $classified += @{type="j_answer"; line=$l}
            $state = "answer"
        }
        elseif ($l -match '^\d+[.\uFF0E]\s*[A-E]\b') {
            # Single/multiple answer
            $classified += @{type="sm_answer"; line=$l}
            $state = "answer"
        }
        elseif ($l -match '^\d+[.\uFF0E]\s*[A-E]{2,}\b') {
            # Multiple choice answer
            $classified += @{type="m_answer"; line=$l}
            $state = "answer"
        }
        else {
            # Question line
            $type = $state
            if ($state -eq "answer") { $type = "unknown" }
            $classified += @{type=$type; line=$l}
        }
    }
    else {
        # Continuation line - append to previous if it exists
        if ($classified.Count -gt 0) {
            $prev = $classified[$classified.Count - 1]
            $prev.line += " " + $l
        }
    }
}

# ========== Phase 4: Extract questions and answers ==========
$judgmentQs = @()
$singleQs = @()
$multiQs = @()
$jAnswers = @{}
$sAnswers = @{}
$mAnswers = @{}

foreach ($item in $classified) {
    $l = $item.line
    
    if ($item.type -eq "judgment_q" -and $l -match '^(\d+)[.\uFF0E]\s*(.+)') {
        $num = [int]$Matches[1]
        $text = $Matches[2]
        # Clean: remove ( )  and junk chars at end
        $text = $text -replace '\s*[\uFF08\(]\s*[\uFF09\)]\s*$', ''
        # Remove standalone junk chars
        foreach ($jc in $junkChars) {
            $text = $text -replace "\s$jc\s", " "
        }
        $text = $text.Trim()
        if ($text.Length -gt 0 -and $num -le 215) {
            $judgmentQs += @{num=$num; q=$text}
        }
    }
    
    if ($item.type -eq "single_q" -and $l -match '^(\d+)[.\uFF0E]\s*(.+)') {
        $num = [int]$Matches[1]
        $rest = $Matches[2]
        # Split question from options
        $optIdx = -1
        if ($rest -match '\sA[.\uFF0E]') {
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
        foreach ($jc in $junkChars) {
            $qtext = $qtext -replace "\s$jc\s", " "
        }
        $qtext = $qtext.Trim()
        
        $options = @()
        $parts = $optsStr -split '(?=[A-E][.\uFF0E])'
        foreach ($p in $parts) {
            $p = $p.Trim()
            if ($p -match '^[A-E][.\uFF0E]' -and $p.Length -gt 2) {
                # Clean option text
                foreach ($jc in $junkChars) {
                    $p = $p -replace $jc.ToString(), ""
                }
                $options += $p.Trim()
            }
        }
        
        if ($qtext.Length -gt 0 -and $num -le 430) {
            $singleQs += @{num=$num; q=$qtext; opts=$options}
        }
    }
    
    if ($item.type -eq "multiple_q" -and $l -match '^(\d+)[.\uFF0E]\s*(.+)') {
        $num = [int]$Matches[1]
        $rest = $Matches[2]
        $optIdx = -1
        if ($rest -match '\sA[.\uFF0E]') {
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
        foreach ($jc in $junkChars) {
            $qtext = $qtext -replace "\s$jc\s", " "
        }
        $qtext = $qtext.Trim()
        
        $options = @()
        $parts = $optsStr -split '(?=[A-E][.\uFF0E])'
        foreach ($p in $parts) {
            $p = $p.Trim()
            if ($p -match '^[A-E][.\uFF0E]' -and $p.Length -gt 2) {
                foreach ($jc in $junkChars) {
                    $p = $p -replace $jc.ToString(), ""
                }
                $options += $p.Trim()
            }
        }
        
        if ($qtext.Length -gt 0 -and $num -le 215) {
            $multiQs += @{num=$num; q=$qtext; opts=$options}
        }
    }
    
    # Parse answers
    if ($item.type -eq "j_answer") {
        $matches = [regex]::Matches($l, '(\d+)\s*[.\uFF0E]?\s*([\u221A\u00D7])')
        foreach ($m in $matches) {
            $num = [int]$m.Groups[1].Value
            $mark = $m.Groups[2].Value
            $jAnswers[$num] = if ($mark -eq [char]0x221A) { "true" } else { "false" }
        }
    }
    
    if ($item.type -eq "sm_answer") {
        $matches = [regex]::Matches($l, '(\d+)\s*[.\uFF0E]?\s*([A-E])\b')
        foreach ($m in $matches) {
            $num = [int]$m.Groups[1].Value
            $letter = $m.Groups[2].Value
            if ($num -le 430) {
                $sAnswers[$num] = $letter
            }
        }
    }
    
    if ($item.type -eq "m_answer") {
        $matches = [regex]::Matches($l, '(\d+)\s*[.\uFF0E]?\s*([A-E]{2,})\b')
        foreach ($m in $matches) {
            $num = [int]$m.Groups[1].Value
            $letters = $m.Groups[2].Value
            if ($num -le 215) {
                $mAnswers[$num] = $letters
            }
        }
        # Also try single letter matches for multi (since multi answers can be on same line as single)
        $matches2 = [regex]::Matches($l, '(\d+)\s*[.\uFF0E]?\s*([A-E])\b')
        foreach ($m in $matches2) {
            $num = [int]$m.Groups[1].Value
            $letter = $m.Groups[2].Value
            if ($num -gt 430 -and $num -le 650) {
                # This is actually multi-choice, but stored as single letter in some rows
                if (-not $mAnswers.ContainsKey($num - 430)) {
                    $mAnswers[$num - 430] = $letter
                }
            }
        }
    }
}

# ========== Phase 5: Generate JS output ==========
$jsLines = New-Object System.Collections.ArrayList
[void]$jsLines.Add("// Auto-generated question bank - 广告设计师三级题库")
[void]$jsLines.Add("// Generated from 广告设计师题库.txt")
[void]$jsLines.Add("const QUESTION_BANK = [")
[void]$jsLines.Add("")

$qid = 1

function EscJS($s) {
    return $s -replace '\\', '\\' -replace '"', '\"' -replace "`r", "" -replace "`n", " "
}

# Judgment questions
foreach ($q in $judgmentQs) {
    $ans = $jAnswers[$q.num]
    if ($ans -eq $null) { continue }
    $eq = EscJS($q.q)
    [void]$jsLines.Add("  {`"id`":$qid,`"part`":`"Part3`",`"type`":`"judgment`",`"question`":`"$eq`",`"options`":[],`"answer`":$ans,`"explanation`":`"`"},")
    $qid++
}

# Single choice questions
foreach ($q in $singleQs) {
    $ans = $sAnswers[$q.num]
    if ($ans -eq $null) { continue }
    $eq = EscJS($q.q)
    $opts = "["
    for ($j = 0; $j -lt $q.opts.Count; $j++) {
        if ($j -gt 0) { $opts += "," }
        $opts += "`"" + (EscJS($q.opts[$j])) + "`""
    }
    $opts += "]"
    [void]$jsLines.Add("  {`"id`":$qid,`"part`":`"Part1`",`"type`":`"single`",`"question`":`"$eq`",`"options`":$opts,`"answer`":`"$ans`",`"explanation`":`"`"},")
    $qid++
}

# Multiple choice questions
foreach ($q in $multiQs) {
    $ans = $mAnswers[$q.num]
    if ($ans -eq $null) { continue }
    $eq = EscJS($q.q)
    $opts = "["
    for ($j = 0; $j -lt $q.opts.Count; $j++) {
        if ($j -gt 0) { $opts += "," }
        $opts += "`"" + (EscJS($q.opts[$j])) + "`""
    }
    $opts += "]"
    $ansArr = "["
    $ansChars = $ans.ToCharArray()
    for ($j = 0; $j -lt $ansChars.Count; $j++) {
        if ($j -gt 0) { $ansArr += "," }
        $ansArr += "`"" + $ansChars[$j] + "`""
    }
    $ansArr += "]"
    [void]$jsLines.Add("  {`"id`":$qid,`"part`":`"Part2`",`"type`":`"multiple`",`"question`":`"$eq`",`"options`":$opts,`"answer`":$ansArr,`"explanation`":`"`"},")
    $qid++
}

[void]$jsLines.Add("];")
[void]$jsLines.Add("")
[void]$jsLines.Add("// Stats: total=" + ($qid - 1) + " | judgment=" + $jAnswers.Count + " | single=" + $sAnswers.Count + " | multiple=" + $mAnswers.Count)

[IO.File]::WriteAllLines($outPath, $jsLines, [Text.Encoding]::UTF8)

# Output stats
$statsOut = "C:\Users\Amelian\CodeBuddy\20260623101704\parse_stats.txt"
@"
=== Parse Stats ===
Total questions generated: $($qid - 1)
Judgment Q parsed: $($judgmentQs.Count), matched answers: $($jAnswers.Count)
Single Q parsed: $($singleQs.Count), matched answers: $($sAnswers.Count)
Multiple Q parsed: $($multiQs.Count), matched answers: $($mAnswers.Count)
"@ | Out-File -Encoding UTF8 $statsOut
