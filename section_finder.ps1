$lines = Get-Content 'C:\Users\Amelian\CodeBuddy\20260623101704\exam_questions_raw.txt' -Encoding UTF8
for ($i = 0; $i -lt $lines.Count; $i++) {
    $line = $lines[$i]
    if ($line -match '一、|二、|三、|理论知识|复习题|答案|参考答案|判断题|单选题|多选题|多项选择题') {
        Write-Host "$($i+1): $line"
    }
}
