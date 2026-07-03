# PowerShell 解析题库脚本
$raw = [IO.File]::ReadAllLines("C:\Users\Amelian\Desktop\广告设计师题库.txt", [Text.Encoding]::UTF8)
$outPath = "C:\Users\Amelian\CodeBuddy\20260623101704\question_bank.json"

# 预处理：合并跨行题目
$junkChars = @('料','资','部','内','侨','中')
$merged = New-Object System.Collections.ArrayList
$currentLine = ""

foreach ($line in $raw) {
    $t = $line.Trim()
    if ($t -eq "") { continue }
    # 跳过纯页码行
    if ($t -match '^-\s*\d+\s*-+\s*$') { continue }
    # 清理垃圾字符
    foreach ($jc in $junkChars) {
        $t = $t -replace "\b$jc\b", ""
    }
    $t = $t.Trim()
    if ($t -eq "") { continue }
    
    # 判断是否为题目编号开头
    if ($t -match '^\d+[\.\uFF0E]') {
        if ($currentLine -ne "") {
            [void]$merged.Add($currentLine)
        }
        $currentLine = $t
    }
    # 判断是否为答案区域
    elseif ($t -match '^[一二三]、' -and $t -match '答案') {
        if ($currentLine -ne "") {
            [void]$merged.Add($currentLine)
        }
        $currentLine = ""
        [void]$merged.Add("@@ANSWERS@@")
    }
    else {
        if ($currentLine -ne "") {
            $currentLine += " " + $t
        } else {
            $currentLine = $t
        }
    }
}
if ($currentLine -ne "") {
    [void]$merged.Add($currentLine)
}

# 写入调试文件
$merged -join "`n" | Out-File -Encoding UTF8 "C:\Users\Amelian\CodeBuddy\20260623101704\debug_merged.txt"

"Total merged lines: $($merged.Count)" | Out-File -Encoding UTF8 "C:\Users\Amelian\CodeBuddy\20260623101704\debug_output.txt"
"=== Parse Complete ===" | Out-File -Encoding UTF8 "C:\Users\Amelian\CodeBuddy\20260623101704\debug_output.txt" -Append
