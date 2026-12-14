# Live checks for POST /links and GET /{short_id}/stats. Prints expected vs actual status.
# Messages are ASCII on purpose: Windows PowerShell 5.1 misreads UTF-8 scripts without a BOM.
#
#   powershell -ExecutionPolicy Bypass -File .\scripts\smoke_test_api.ps1
#   powershell -ExecutionPolicy Bypass -File .\scripts\smoke_test_api.ps1 -ApiEndpoint https://<id>.execute-api.us-east-1.amazonaws.com/Prod

param(
    [string]$ApiEndpoint,
    [string]$StackName = "serverless-url-shortener",
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"

if (-not $ApiEndpoint) {
    $ApiEndpoint = aws cloudformation describe-stacks --stack-name $StackName --region $Region `
        --query "Stacks[0].Outputs[?OutputKey=='ApiEndpoint'].OutputValue" --output text
    if ($LASTEXITCODE -ne 0 -or -not $ApiEndpoint) { throw "Cannot read ApiEndpoint from stack '$StackName'." }
}
$ApiEndpoint = $ApiEndpoint.TrimEnd("/")
$script:failures = 0

function Invoke-Case([string]$Name, [int]$Expected, [string]$Method, [string]$Path, [string]$Body) {
    $params = @{ Uri = "$ApiEndpoint$Path"; Method = $Method; UseBasicParsing = $true }
    if ($Body) { $params.Body = $Body; $params.ContentType = "application/json" }
    try {
        $response = Invoke-WebRequest @params
        $status = [int]$response.StatusCode
        $content = $response.Content
    }
    catch {
        # Windows PowerShell throws on 4xx/5xx; the body is still in the response stream.
        $errorResponse = $_.Exception.Response
        if (-not $errorResponse) { throw }
        $status = [int]$errorResponse.StatusCode
        $stream = $errorResponse.GetResponseStream()
        $stream.Position = 0
        $content = (New-Object System.IO.StreamReader($stream)).ReadToEnd()
    }

    $verdict = "PASS"
    if ($status -ne $Expected) { $verdict = "FAIL"; $script:failures++ }
    Write-Host "[$verdict] $Name : expected $Expected, got $status"
    Write-Host "       $content"
    return $content
}

Write-Host "API: $ApiEndpoint  ($(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'))"

$created = Invoke-Case "POST valid URL" 201 "POST" "/links" '{"long_url":"https://aws.amazon.com/dynamodb/","ttl_seconds":3600}'
$null = Invoke-Case "POST javascript: scheme" 400 "POST" "/links" '{"long_url":"javascript:alert(1)"}'
$null = Invoke-Case "POST localhost" 400 "POST" "/links" '{"long_url":"http://localhost:3000/"}'
$null = Invoke-Case "POST metadata IP" 400 "POST" "/links" '{"long_url":"http://169.254.169.254/latest/meta-data/"}'
$null = Invoke-Case "POST URL over 2048 chars" 400 "POST" "/links" ('{"long_url":"https://example.com/' + ("a" * 2048) + '"}')
$null = Invoke-Case "POST ttl_seconds too small" 400 "POST" "/links" '{"long_url":"https://example.com","ttl_seconds":5}'
$null = Invoke-Case "POST broken JSON" 400 "POST" "/links" '{broken'

$shortId = ($created | ConvertFrom-Json).short_id
if ($shortId) { $null = Invoke-Case "GET stats of new link" 200 "GET" "/$shortId/stats" }
$null = Invoke-Case "GET stats of unknown id" 404 "GET" "/zzzz0000/stats"
$null = Invoke-Case "GET stats bad format" 400 "GET" "/ab/stats"

if ($script:failures) { Write-Host "$script:failures case(s) FAILED"; exit 1 }
Write-Host "All cases passed."
