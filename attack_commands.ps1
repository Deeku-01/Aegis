# WAF Attack Simulation - PowerShell Commands
# Run these commands to generate live attack traffic

$WAF_URL = "http://localhost:8000"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "WAF Attack Simulation - PowerShell Commands" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "WAF URL: $WAF_URL" -ForegroundColor Yellow
Write-Host "Dashboard: $WAF_URL/dashboard" -ForegroundColor Yellow
Write-Host ""

# Phase 1: Normal Traffic
Write-Host "=== PHASE 1: Normal Traffic ===" -ForegroundColor Blue
Write-Host "Sending normal user requests..."
Invoke-WebRequest -Uri "$WAF_URL/search?q=hello" -UseBasicParsing | Out-Null; Write-Host "✓ Normal request 1" -ForegroundColor Green
Start-Sleep -Milliseconds 300
Invoke-WebRequest -Uri "$WAF_URL/search?q=world" -UseBasicParsing | Out-Null; Write-Host "✓ Normal request 2" -ForegroundColor Green
Start-Sleep -Milliseconds 300
Invoke-WebRequest -Uri "$WAF_URL/search?q=test" -UseBasicParsing | Out-Null; Write-Host "✓ Normal request 3" -ForegroundColor Green
Start-Sleep -Milliseconds 300
Invoke-WebRequest -Uri "$WAF_URL/search?q=products" -UseBasicParsing | Out-Null; Write-Host "✓ Normal request 4" -ForegroundColor Green
Start-Sleep -Milliseconds 300
Invoke-WebRequest -Uri "$WAF_URL/search?q=about" -UseBasicParsing | Out-Null; Write-Host "✓ Normal request 5" -ForegroundColor Green
Write-Host ""

# Phase 2: SQL Injection Attacks
Write-Host "=== PHASE 2: SQL Injection Attacks ===" -ForegroundColor Red
Write-Host "Launching SQL injection attempts..."
try {
    $response = Invoke-WebRequest -Uri "$WAF_URL/search?q=' OR 1=1--" -UseBasicParsing -ErrorAction Stop
    if ($response.StatusCode -eq 403 -or $response.StatusCode -eq 429 -or $response.Content -match "blocked|banned") {
        Write-Host "✗ BLOCKED: SQLi OR 1=1" -ForegroundColor Red
    } else {
        Write-Host "✓ ALLOWED (unexpected)" -ForegroundColor Green
    }
} catch {
    if ($_.Exception.Response.StatusCode -eq 403 -or $_.Exception.Response.StatusCode -eq 429) {
        Write-Host "✗ BLOCKED: SQLi OR 1=1" -ForegroundColor Red
    }
}
Start-Sleep -Milliseconds 500

try {
    $response = Invoke-WebRequest -Uri "$WAF_URL/search?q=union select" -UseBasicParsing -ErrorAction Stop
    if ($response.StatusCode -eq 403 -or $response.StatusCode -eq 429 -or $response.Content -match "blocked|banned") {
        Write-Host "✗ BLOCKED: SQLi UNION SELECT" -ForegroundColor Red
    } else {
        Write-Host "✓ ALLOWED (unexpected)" -ForegroundColor Green
    }
} catch {
    if ($_.Exception.Response.StatusCode -eq 403 -or $_.Exception.Response.StatusCode -eq 429) {
        Write-Host "✗ BLOCKED: SQLi UNION SELECT" -ForegroundColor Red
    }
}
Start-Sleep -Milliseconds 500

try {
    $response = Invoke-WebRequest -Uri "$WAF_URL/search?q=sleep(5)" -UseBasicParsing -ErrorAction Stop
    if ($response.StatusCode -eq 403 -or $response.StatusCode -eq 429 -or $response.Content -match "blocked|banned") {
        Write-Host "✗ BLOCKED: SQLi sleep()" -ForegroundColor Red
    } else {
        Write-Host "✓ ALLOWED (unexpected)" -ForegroundColor Green
    }
} catch {
    if ($_.Exception.Response.StatusCode -eq 403 -or $_.Exception.Response.StatusCode -eq 429) {
        Write-Host "✗ BLOCKED: SQLi sleep()" -ForegroundColor Red
    }
}
Write-Host ""

# Phase 3: XSS Attacks
Write-Host "=== PHASE 3: XSS Attacks ===" -ForegroundColor Red
Write-Host "Launching XSS attempts..."
$encodedXSS = [System.Web.HttpUtility]::UrlEncode("<script>alert('xss')</script>")
try {
    $response = Invoke-WebRequest -Uri "$WAF_URL/search?q=$encodedXSS" -UseBasicParsing -ErrorAction Stop
    if ($response.StatusCode -eq 403 -or $response.StatusCode -eq 429 -or $response.Content -match "blocked|banned") {
        Write-Host "✗ BLOCKED: XSS script tag" -ForegroundColor Red
    } else {
        Write-Host "✓ ALLOWED (unexpected)" -ForegroundColor Green
    }
} catch {
    if ($_.Exception.Response.StatusCode -eq 403 -or $_.Exception.Response.StatusCode -eq 429) {
        Write-Host "✗ BLOCKED: XSS script tag" -ForegroundColor Red
    }
}
Start-Sleep -Milliseconds 500

$encodedXSS2 = [System.Web.HttpUtility]::UrlEncode("javascript:alert('xss')")
try {
    $response = Invoke-WebRequest -Uri "$WAF_URL/search?q=$encodedXSS2" -UseBasicParsing -ErrorAction Stop
    if ($response.StatusCode -eq 403 -or $response.StatusCode -eq 429 -or $response.Content -match "blocked|banned") {
        Write-Host "✗ BLOCKED: XSS javascript:" -ForegroundColor Red
    } else {
        Write-Host "✓ ALLOWED (unexpected)" -ForegroundColor Green
    }
} catch {
    if ($_.Exception.Response.StatusCode -eq 403 -or $_.Exception.Response.StatusCode -eq 429) {
        Write-Host "✗ BLOCKED: XSS javascript:" -ForegroundColor Red
    }
}
Write-Host ""

# Phase 4: Rate Limit Flood
Write-Host "=== PHASE 4: Rate Limit Flood ===" -ForegroundColor Yellow
Write-Host "Sending 15 rapid requests to trigger rate limiting..."
for ($i = 1; $i -le 15; $i++) {
    try {
        $response = Invoke-WebRequest -Uri "$WAF_URL/search?q=flood$i" -UseBasicParsing -ErrorAction Stop
        Write-Host "✓ Request $i`: ALLOWED ($($response.StatusCode))" -ForegroundColor Green
    } catch {
        $statusCode = $_.Exception.Response.StatusCode.value__
        if ($statusCode -eq 429) {
            Write-Host "✗ Request $i`: RATE LIMITED (429)" -ForegroundColor Red
        } elseif ($statusCode -eq 403) {
            Write-Host "✗ Request $i`: BLOCKED (403)" -ForegroundColor Red
        }
    }
    Start-Sleep -Milliseconds 100
}
Write-Host ""

# Phase 5: POST Attacks
Write-Host "=== PHASE 5: POST Request Attacks ===" -ForegroundColor Red
Write-Host "Testing POST-based attacks..."
try {
    $body = @{username="admin"; password="password"} | ConvertTo-Json
    $response = Invoke-WebRequest -Uri "$WAF_URL/login" -Method POST -Body $body -ContentType "application/json" -UseBasicParsing -ErrorAction Stop
    Write-Host "✓ Normal POST login" -ForegroundColor Green
} catch {
    Write-Host "✗ Unexpected response" -ForegroundColor Red
}
Start-Sleep -Milliseconds 500

try {
    $body = @{username="' OR 1=1--"; password="anything"} | ConvertTo-Json
    $response = Invoke-WebRequest -Uri "$WAF_URL/login" -Method POST -Body $body -ContentType "application/json" -UseBasicParsing -ErrorAction Stop
    if ($response.StatusCode -eq 403 -or $response.StatusCode -eq 429 -or $response.Content -match "blocked|banned") {
        Write-Host "✗ BLOCKED: SQLi in POST" -ForegroundColor Red
    }
} catch {
    if ($_.Exception.Response.StatusCode -eq 403 -or $_.Exception.Response.StatusCode -eq 429) {
        Write-Host "✗ BLOCKED: SQLi in POST" -ForegroundColor Red
    }
}
Write-Host ""

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Attack simulation complete!" -ForegroundColor Green
Write-Host "Check dashboard at: $WAF_URL/dashboard" -ForegroundColor Yellow
Write-Host "==========================================" -ForegroundColor Cyan
