[CmdletBinding()]
param(
    [string]$BaseUrl = "http://127.0.0.1:8000/api"
)

$ErrorActionPreference = "Stop"

function Assert-Equal {
    param(
        [string]$Label,
        $Actual,
        $Expected
    )

    if ($Actual -ne $Expected) {
        throw "$Label failed. Expected '$Expected' but got '$Actual'."
    }
}

function New-TestPdf {
    param(
        [string]$Path,
        [string]$Text
    )

    $escapedText = $Text.Replace("\", "\\").Replace("(", "\(").Replace(")", "\)")
    $content = @"
%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Count 1 /Kids [3 0 R] >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>
endobj
4 0 obj
<< /Length 52 >>
stream
BT
/F1 18 Tf
36 72 Td
($escapedText) Tj
ET
endstream
endobj
5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj
xref
0 6
0000000000 65535 f 
0000000010 00000 n 
0000000063 00000 n 
0000000120 00000 n 
0000000246 00000 n 
0000000348 00000 n 
trailer
<< /Size 6 /Root 1 0 R >>
startxref
418
%%EOF
"@
    Set-Content -LiteralPath $Path -Value $content -Encoding ascii
}

$email = "smoke-$([guid]::NewGuid().ToString('N').Substring(0, 8))@example.com"
$password = "Password123!"
$pdfPath = Join-Path ([System.IO.Path]::GetTempPath()) "api-smoke-$([guid]::NewGuid().ToString('N')).pdf"

try {
    $health = Invoke-RestMethod -Method Get -Uri "$BaseUrl/health"
    Assert-Equal -Label "Health check" -Actual $health.message -Expected "ok"

    $registerBody = @{
        email = $email
        password = $password
    } | ConvertTo-Json
    $register = Invoke-RestMethod -Method Post -Uri "$BaseUrl/auth/register" -ContentType "application/json" -Body $registerBody
    if (-not $register.access_token) {
        throw "Register failed. No access token returned."
    }

    $token = $register.access_token
    $headers = @{ Authorization = "Bearer $token" }

    New-TestPdf -Path $pdfPath -Text "Service desk opens at 9 AM"
    $uploadJson = curl.exe -s -X POST "$BaseUrl/files/upload" -H "Authorization: Bearer $token" -F "file=@$pdfPath;type=application/pdf"
    $upload = $uploadJson | ConvertFrom-Json
    if (-not $upload.id) {
        throw "Upload failed. Response: $uploadJson"
    }

    $files = Invoke-RestMethod -Method Get -Uri "$BaseUrl/files" -Headers $headers
    if (@($files).Count -lt 1) {
        throw "List files failed. Expected at least one file."
    }

    $summary = Invoke-RestMethod -Method Get -Uri "$BaseUrl/files/$($upload.id)/summary" -Headers $headers
    if (-not $summary.detailed_summary) {
        throw "Summary failed. No detailed summary returned."
    }

    $knownBody = @{
        question = "When does the service desk open?"
        file_ids = @($upload.id)
    } | ConvertTo-Json
    $knownAnswer = Invoke-RestMethod -Method Post -Uri "$BaseUrl/chat/ask" -Headers $headers -ContentType "application/json" -Body $knownBody
    if ($knownAnswer.answer -notmatch "9 AM") {
        throw "Known-answer chat test failed. Response: $($knownAnswer.answer)"
    }
    if (@($knownAnswer.citations).Count -lt 1) {
        throw "Known-answer chat test failed. Expected at least one citation."
    }

    $unknownBody = @{
        question = "What is the refund policy?"
        file_ids = @($upload.id)
    } | ConvertTo-Json
    $unknownAnswer = Invoke-RestMethod -Method Post -Uri "$BaseUrl/chat/ask" -Headers $headers -ContentType "application/json" -Body $unknownBody
    Assert-Equal -Label "Unknown-answer fallback" -Actual $unknownAnswer.answer -Expected "I could not find this information in the uploaded files."

    $history = Invoke-RestMethod -Method Get -Uri "$BaseUrl/chat/history" -Headers $headers
    if (@($history).Count -lt 4) {
        throw "Chat history failed. Expected at least four messages after two questions."
    }

    [pscustomobject]@{
        status = "passed"
        base_url = $BaseUrl
        registered_email = $email
        uploaded_file_id = $upload.id
        files_count = @($files).Count
        known_answer = $knownAnswer.answer
        unknown_answer = $unknownAnswer.answer
        history_count = @($history).Count
    } | ConvertTo-Json -Depth 4
}
finally {
    if (Test-Path -LiteralPath $pdfPath) {
        Remove-Item -LiteralPath $pdfPath -Force
    }
}
