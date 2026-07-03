# Pure ASCII PowerShell script - no Chinese chars in source
# Parse question bank and generate JS data file

$rawPath = "C:\Users\Amelian\CodeBuddy\20260623101704\question_bank.txt"
$outPath = "C:\Users\Amelian\CodeBuddy\20260623101704\questions_data.js"
$statsPath = "C:\Users\Amelian\CodeBuddy\20260623101704\parse_stats.txt"

$lines = Get-Content $rawPath -Encoding UTF8

# Junk chars (unicode)
$J1 = [char]0x6599  # Liao
$J2 = [char]0x8D44  # Zi
$J3 = [char]0x90E8  # Bu
$J4 = [char]0x5185  # Nei
$J5 = [char]0x4FA8  # Qiao
$J6 = [char]0x4E2D  # Zhong
$junkList = @($J1, $J2, $J3, $J4, $J5, $J6)

# Phase 1: Clean lines
$cleaned = New-Object System.Collections.ArrayList
foreach ($line in $lines) {
    $t = $line.Trim()
    if ($t.Length -eq 0) { continue }
    if ($t -match '^-\s*\d+\s*-+\s*$') { continue }
    
    # Check if line is only junk chars
    $hasReal = $false
    foreach ($ch in $t.ToCharArray()) {
        if ($junkList -notcontains $ch -and $ch -ne ' ') {
            $hasReal = $true
            break
        }
    }
    if (-not $hasReal) { continue }
    [void]$cleaned.Add($t)
}

# Phase 2: Merge lines - detect numbered items and options
$merged = New-Object System.Collections.ArrayList
$current = ""

foreach ($line in $cleaned) {
    # Is this a numbered item?
    if ($line -match '^(\d+)[.\uFF0E]') {
        if ($current.Length -gt 0) { [void]$merged.Add($current) }
        $current = $line
    }
    # Is this an option line?
    elseif ($line -match '^[A-E][.\uFF0E]') {
        if ($current.Length -gt 0) {
            $current += " " + $line
        } else {
            $current = $line
        }
    }
    # Is this a section header?
    elseif ($line -match '^[一二三四五六七八九十]、') {
        if ($current.Length -gt 0) { [void]$merged.Add($current) }
        $current = ""
        [void]$merged.Add("HEADER:" + $line)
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

# Phase 3: Detect state based on headers
# Key Chinese chars for matching:
$CH_PAN = [char]0x5224  # pan4
$CH_DAN = [char]0x5355  # dan1
$CH_DUO = [char]0x591A  # duo1
$CH_DA = [char]0x7B54   # da2
$CH_AN = [char]0x6848   # an4

$state = "none"
$judgmentQs = New-Object System.Collections.ArrayList
$singleQs = New-Object System.Collections.ArrayList
$multiQs = New-Object System.Collections.ArrayList
$jAnswers = @{}
$sAnswers = @{}
$mAnswers = @{}

foreach ($line in $merged) {
    if ($line -match '^HEADER:') {
        $h = $line.Substring(7)
        if ($h.Contains($CH_PAN)) {
            $state = "judgment"
            continue
        }
        if ($h.Contains($CH_DAN)) {
            $state = "single"
            continue
        }
        if ($h.Contains($CH_DUO)) {
            $state = "multiple"
            continue
        }
        if ($h.Contains($CH_DA) -and $h.Contains($CH_AN)) {
            $state = "answer"
            continue
        }
        continue
    }
    
    # Must be a numbered item
    if (-not ($line -match '^(\d+)[.\uFF0E]')) { continue }
    $num = [int]$Matches[1]
    
    # Clean junk chars from line (but only standalone ones between words)
    $cleanLine = $line
    foreach ($jc in $junkList) {
        # Replace " jc " with " "
        $cleanLine = $cleanLine -replace " $jc ", " "
        # Replace " jc" at start of word
        $cleanLine = $cleanLine -replace " $jc([^\w])", "`$1"
        # Replace trailing junk
        $cleanLine = $cleanLine -replace "$jc$", ""
    }
    $cleanLine = $cleanLine.Trim()
    
    if ($state -eq "judgment") {
        if ($num -ge 1 -and $num -le 215) {
            if ($cleanLine -match '^(\d+)[.\uFF0E]\s*(.+)') {
                $qtext = $Matches[2]
                $qtext = $qtext -replace '\s*[\uFF08\(]\s*[\uFF09\)]\s*$', ''
                $qtext = $qtext.Trim()
                [void]$judgmentQs.Add(@{num=$num; q=$qtext})
            }
        }
    }
    elseif ($state -eq "single") {
        if ($num -ge 1 -and $num -le 430) {
            if ($cleanLine -match '^(\d+)[.\uFF0E]\s*(.+)') {
                $rest = $Matches[2]
                # Find first option
                $optStart = -1
                $idx1 = $rest.IndexOf("A.")
                $idx2 = $rest.IndexOf("A" + [char]0xFF0E)
                if ($idx1 -ge 0 -and ($idx2 -lt 0 -or $idx1 -lt $idx2)) { $optStart = $idx1 }
                elseif ($idx2 -ge 0) { $optStart = $idx2 }
                
                if ($optStart -gt 0) {
                    $qtext = $rest.Substring(0, $optStart).Trim()
                    $optsStr = $rest.Substring($optStart)
                } else {
                    $qtext = $rest.Trim()
                    $optsStr = ""
                }
                $qtext = $qtext -replace '\s*[\uFF08\(]\s*[\uFF09\)]\s*$', ''
                $qtext = $qtext.Trim()
                
                $options = New-Object System.Collections.ArrayList
                $parts = $optsStr -split '(?=[A-E][.\uFF0E])'
                foreach ($p in $parts) {
                    $p = $p.Trim()
                    if ($p -match '^[A-E][.\uFF0E]' -and $p.Length -gt 2) {
                        foreach ($jc in $junkList) {
                            $p = $p -replace $jc.ToString(), ""
                        }
                        [void]$options.Add($p.Trim())
                    }
                }
                [void]$singleQs.Add(@{num=$num; q=$qtext; opts=$options})
            }
        }
    }
    elseif ($state -eq "multiple") {
        if ($num -ge 1 -and $num -le 215) {
            if ($cleanLine -match '^(\d+)[.\uFF0E]\s*(.+)') {
                $rest = $Matches[2]
                $optStart = -1
                $idx1 = $rest.IndexOf("A.")
                $idx2 = $rest.IndexOf("A" + [char]0xFF0E)
                if ($idx1 -ge 0 -and ($idx2 -lt 0 -or $idx1 -lt $idx2)) { $optStart = $idx1 }
                elseif ($idx2 -ge 0) { $optStart = $idx2 }
                
                if ($optStart -gt 0) {
                    $qtext = $rest.Substring(0, $optStart).Trim()
                    $optsStr = $rest.Substring($optStart)
                } else {
                    $qtext = $rest.Trim()
                    $optsStr = ""
                }
                $qtext = $qtext -replace '\s*[\uFF08\(]\s*[\uFF09\)]\s*$', ''
                $qtext = $qtext.Trim()
                
                $options = New-Object System.Collections.ArrayList
                $parts = $optsStr -split '(?=[A-E][.\uFF0E])'
                foreach ($p in $parts) {
                    $p = $p.Trim()
                    if ($p -match '^[A-E][.\uFF0E]' -and $p.Length -gt 2) {
                        foreach ($jc in $junkList) {
                            $p = $p -replace $jc.ToString(), ""
                        }
                        [void]$options.Add($p.Trim())
                    }
                }
                [void]$multiQs.Add(@{num=$num; q=$qtext; opts=$options})
            }
        }
    }
    elseif ($state -eq "answer") {
        # Parse answers based on content
        $CH_TICK = [char]0x221A  # check mark
        $CH_CROSS = [char]0x00D7  # cross mark
        
        if ($cleanLine -match $CH_TICK -or $cleanLine -match $CH_CROSS) {
            # Judgment answers
            $m = [regex]::Matches($cleanLine, '(\d+)\s*[.\uFF0E]?\s*([\u221A\u00D7])')
            foreach ($match in $m) {
                $n = [int]$match.Groups[1].Value
                $mark = $match.Groups[2].Value
                $jAnswers[$n] = if ($mark -eq $CH_TICK) { "true" } else { "false" }
            }
        }
        elseif ($cleanLine -match '(\d+)\s*[.\uFF0E]?\s*([A-E]{2,})') {
            # Multiple choice answers (2+ letters)
            $m = [regex]::Matches($cleanLine, '(\d+)\s*[.\uFF0E]?\s*([A-E]{2,})')
            foreach ($match in $m) {
                $n = [int]$match.Groups[1].Value
                $letters = $match.Groups[2].Value
                if ($n -le 215) {
                    $mAnswers[$n] = $letters
                }
            }
        }
        elseif ($cleanLine -match '(\d+)\s*[.\uFF0E]?\s*([A-E])\b') {
            # Single choice answers
            $m = [regex]::Matches($cleanLine, '(\d+)\s*[.\uFF0E]?\s*([A-E])\b')
            foreach ($match in $m) {
                $n = [int]$match.Groups[1].Value
                $letter = $match.Groups[2].Value
                if ($n -le 430) {
                    $sAnswers[$n] = $letter
                }
            }
        }
    }
}

# ========== Generate JS output ==========
$jsLines = New-Object System.Collections.ArrayList
[void]$jsLines.Add("// Auto-generated question bank")
[void]$jsLines.Add("const QUESTION_BANK = [")

$qid = 1

# Helper: escape for JS string
function EscJS($s) {
    $r = $s -replace '\\', '\\'
    $r = $r -replace '"', '\"'
    $r = $r -replace "`r`n", " "
    $r = $r -replace "`n", " "
    $r = $r -replace "`r", " "
    return $r.Trim()
}

# Judgment questions
foreach ($q in $judgmentQs) {
    $ans = $jAnswers[$q.num]
    if ($ans -eq $null) { continue }
    $eq = EscJS($q.q)
    [void]$jsLines.Add('  {"id":' + $qid + ',"part":"Part3","type":"judgment","question":"' + $eq + '","options":[],"answer":' + $ans + ',"explanation":""},')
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
        $opts += '"' + (EscJS($q.opts[$j])) + '"'
    }
    $opts += "]"
    [void]$jsLines.Add('  {"id":' + $qid + ',"part":"Part1","type":"single","question":"' + $eq + '","options":' + $opts + ',"answer":"' + $ans + '","explanation":""},')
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
        $opts += '"' + (EscJS($q.opts[$j])) + '"'
    }
    $opts += "]"
    $ansChars = $ans.ToCharArray()
    $ansArr = "["
    for ($j = 0; $j -lt $ansChars.Count; $j++) {
        if ($j -gt 0) { $ansArr += "," }
        $ansArr += '"' + $ansChars[$j] + '"'
    }
    $ansArr += "]"
    [void]$jsLines.Add('  {"id":' + $qid + ',"part":"Part2","type":"multiple","question":"' + $eq + '","options":' + $opts + ',"answer":' + $ansArr + ',"explanation":""},')
    $qid++
}

[void]$jsLines.Add("];")

# Write output
[IO.File]::WriteAllLines($outPath, $jsLines, [Text.Encoding]::UTF8)

# Write stats
$totalQuestions = $qid - 1
$stats = @"
=== Parse Stats ===
Total questions in JS: $totalQuestions
Judgment parsed: $($judgmentQs.Count), answers matched: $($jAnswers.Count)
Single parsed: $($singleQs.Count), answers matched: $($sAnswers.Count)
Multiple parsed: $($multiQs.Count), answers matched: $($mAnswers.Count)
"@
[IO.File]::WriteAllText($statsPath, $stats, [Text.Encoding]::UTF8)
