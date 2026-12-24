param(
    [string]$BaseUrl = 'http://127.0.0.1:8000',
    [string]$Model = 'qwen2.5-0.5b-instruct',
    [string]$Prompt = 'Say hello.'
)

if ($env:INFERGATE_API_KEY -notmatch '^[A-Za-z0-9_-]+$') {
    throw 'Set INFERGATE_API_KEY to the URL-safe token generated in DEVELOPMENT.md'
}
$body = @{
    model = $Model
    messages = @(@{ role = 'user'; content = $Prompt })
    stream = $false
} | ConvertTo-Json -Depth 5 -Compress
$bodyFile = New-TemporaryFile
try {
    [System.IO.File]::WriteAllText($bodyFile.FullName, $body, [System.Text.UTF8Encoding]::new($false))
    $curlConfig = 'header = "Authorization: Bearer {0}"' -f $env:INFERGATE_API_KEY
    $curlArguments = @('--config', '-', '--fail-with-body', '--silent', '--show-error',
        '--header', 'Content-Type: application/json', '--data-binary', "@$($bodyFile.FullName)",
        "$BaseUrl/v1/chat/completions")
    $curlConfig | curl.exe @curlArguments
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
} finally {
    Remove-Item -LiteralPath $bodyFile.FullName
}
