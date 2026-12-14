# Upload frontend/ to the S3 website bucket, with config.js pointing at the deployed API.
# Messages are ASCII on purpose: Windows PowerShell 5.1 misreads UTF-8 scripts without a BOM.
#
#   powershell -ExecutionPolicy Bypass -File .\scripts\deploy_frontend.ps1
#   powershell -ExecutionPolicy Bypass -File .\scripts\deploy_frontend.ps1 -StackName my-stack -Region us-east-1

param(
    [string]$StackName = "serverless-url-shortener",
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"

$json = aws cloudformation describe-stacks --stack-name $StackName --region $Region --query "Stacks[0].Outputs" --output json
if ($LASTEXITCODE -ne 0) {
    throw "Cannot read stack '$StackName' in $Region. Run 'sam deploy' first and check your AWS credentials."
}
$outputs = $json | Out-String | ConvertFrom-Json

function Get-StackOutput([string]$Key) {
    $value = ($outputs | Where-Object { $_.OutputKey -eq $Key }).OutputValue
    if (-not $value) { throw "Stack '$StackName' has no output '$Key'." }
    return $value
}

$apiEndpoint = Get-StackOutput "ApiEndpoint"
$bucket = Get-StackOutput "FrontendBucketName"
$websiteUrl = Get-StackOutput "WebsiteURL"

# Build in a temp folder so the tracked frontend/config.js is never modified.
$source = Join-Path $PSScriptRoot "..\frontend"
$build = Join-Path ([System.IO.Path]::GetTempPath()) ("url-shortener-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $build | Out-Null

try {
    Copy-Item -Path (Join-Path $source "*") -Destination $build -Recurse -Exclude ".gitkeep"
    Set-Content -Path (Join-Path $build "config.js") -Encoding ascii -Value "window.API_BASE_URL = `"$apiEndpoint`";"

    # no-cache: browsers must revalidate, otherwise an old config.js survives a redeploy.
    aws s3 sync $build "s3://$bucket" --delete --cache-control "no-cache" --region $Region
    if ($LASTEXITCODE -ne 0) { throw "aws s3 sync failed." }
}
finally {
    Remove-Item -Path $build -Recurse -Force
}

Write-Host "API endpoint : $apiEndpoint"
Write-Host "Website URL  : $websiteUrl"
