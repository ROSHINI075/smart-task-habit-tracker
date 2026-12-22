<#
.SYNOPSIS
    Static Quality Assurance (QA) script for Smart Task & Habit Tracker.
.DESCRIPTION
    Verifies required project files exist, checks template/HTML/CSS/JS asset
    references, checks balanced braces and Jinja2 block tags, and runs Python
    syntax checks if Python is available. Reports clear PASS/FAIL output.
#>

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PassCount = 0
$FailCount = 0

function Report-Pass {
    param([string]$Message)
    $script:PassCount++
    Write-Host "[PASS] $Message" -ForegroundColor Green
}

function Report-Fail {
    param([string]$Message)
    $script:FailCount++
    Write-Host "[FAIL] $Message" -ForegroundColor Red
}

function Test-BalancedDelimiters {
    param(
        [string]$FilePath,
        [string]$Label
    )
    $raw = Get-Content -Path $FilePath -Raw -Encoding UTF8
    $isCss = $FilePath.EndsWith('.css')
    $chars = $raw.ToCharArray()
    $len = $chars.Length

    $curly = 0
    $paren = 0
    $inSingle = $false
    $inDouble = $false
    $inLineComment = $false
    $inBlockComment = $false
    $inRegex = $false
    $inRegexClass = $false
    $lastToken = ''

    # Stack tracking template literal nesting (`...${ ... `...` ... }...`)
    $modeStack = New-Object System.Collections.Generic.Stack[string]
    $modeStack.Push('code')
    $exprBraceStack = New-Object System.Collections.Generic.Stack[int]

    for ($i = 0; $i -lt $len; $i++) {
        $ch = $chars[$i]
        $next = if ($i + 1 -lt $len) { $chars[$i + 1] } else { [char]0 }
        $mode = $modeStack.Peek()

        if ($mode -eq 'tmpl') {
            if ($ch -eq '\') { $i++; continue }
            if ($ch -eq '`') {
                [void]$modeStack.Pop()
                $lastToken = ')'
                continue
            }
            if ($ch -eq '$' -and $next -eq '{') {
                $curly++
                $exprBraceStack.Push($curly - 1)
                $modeStack.Push('code')
                $lastToken = '{'
                $i++
                continue
            }
            continue
        }

        if ($inLineComment) {
            if ($ch -eq "`n") { $inLineComment = $false }
            continue
        }
        if ($inBlockComment) {
            if ($ch -eq '*' -and $next -eq '/') {
                $inBlockComment = $false
                $i++
            }
            continue
        }
        if ($inRegex) {
            if ($ch -eq '\') {
                $i++
                continue
            }
            if ($ch -eq '[' -and -not $inRegexClass) {
                $inRegexClass = $true
            } elseif ($ch -eq ']' -and $inRegexClass) {
                $inRegexClass = $false
            } elseif ($ch -eq '/' -and -not $inRegexClass) {
                $inRegex = $false
                $lastToken = ')'
            }
            continue
        }
        if ($inSingle) {
            if ($ch -eq '\') { $i++; continue }
            if ($ch -eq "'") { $inSingle = $false; $lastToken = ')' }
            continue
        }
        if ($inDouble) {
            if ($ch -eq '\') { $i++; continue }
            if ($ch -eq '"') { $inDouble = $false; $lastToken = ')' }
            continue
        }

        if ($ch -eq '/' -and $next -eq '*') {
            $inBlockComment = $true
            $i++
            continue
        }
        if (-not $isCss -and $ch -eq '/' -and $next -eq '/') {
            $inLineComment = $true
            $i++
            continue
        }
        if (-not $isCss -and $ch -eq '/' -and ($lastToken -in @('', '(', '=', ',', ':', '[', '!', '&', '|', '?', '{', '}', ';'))) {
            $inRegex = $true
            continue
        }
        if ($ch -eq "'") { $inSingle = $true; continue }
        if ($ch -eq '"') { $inDouble = $true; continue }
        if (-not $isCss -and $ch -eq '`') {
            $modeStack.Push('tmpl')
            continue
        }

        if ($ch -eq '{') { $curly++ }
        elseif ($ch -eq '}') {
            $curly--
            if ($curly -lt 0) {
                Report-Fail "$Label has extra closing curly braces"
                return
            }
            if ($exprBraceStack.Count -gt 0 -and $curly -eq $exprBraceStack.Peek()) {
                [void]$exprBraceStack.Pop()
                [void]$modeStack.Pop()
                $lastToken = ')'
                continue
            }
        } elseif ($ch -eq '(') { $paren++ }
        elseif ($ch -eq ')') {
            $paren--
            if ($paren -lt 0) {
                Report-Fail "$Label has extra closing parentheses"
                return
            }
        }

        if (-not [char]::IsWhiteSpace($ch)) {
            $lastToken = [string]$ch
        }
    }

    if ($curly -ne 0) {
        Report-Fail "$Label has unbalanced curly braces (net depth $curly)"
    } elseif ($paren -ne 0) {
        Report-Fail "$Label has unbalanced parentheses (net depth $paren)"
    } elseif ($modeStack.Count -ne 1) {
        Report-Fail "$Label has unclosed template literal"
    } else {
        Report-Pass "$Label delimiter balance verified"
    }
}

Write-Host "=== Smart Task & Habit Tracker Static QA ===" -ForegroundColor Cyan
Write-Host "Project Root: $ProjectRoot`n"

# 1. Verify required files exist
$ExpectedFiles = @(
    "app.py",
    "database.py",
    "security.py",
    "requirements.txt",
    "README.md",
    "docs\PROJECT_GUIDE.md",
    "docs\APPLICATION_OUTLINE.md",
    "static\css\style.css",
    "static\js\main.js",
    "templates\home.html",
    "templates\base.html",
    "templates\auth.html",
    "templates\dashboard.html",
    "templates\tasks.html",
    "templates\habits.html",
    "templates\achievements.html",
    "templates\ai.html",
    "templates\notifications.html",
    "templates\profile.html",
    "standalone\index.html",
    "standalone\style.css",
    "standalone\app.js",
    "tests\test_app.py",
    "tests\run_checks.ps1"
)

foreach ($relPath in $ExpectedFiles) {
    $fullPath = Join-Path $ProjectRoot $relPath
    if (Test-Path -Path $fullPath -PathType Leaf) {
        Report-Pass "Exists: $relPath"
    } else {
        Report-Fail "Missing required file: $relPath"
    }
}

# 2. Check HTML / Jinja2 template references and block tags
$TemplateFiles = Get-ChildItem -Path (Join-Path $ProjectRoot "templates") -Filter "*.html" -ErrorAction SilentlyContinue
foreach ($tpl in $TemplateFiles) {
    $content = Get-Content -Path $tpl.FullName -Raw -Encoding UTF8

    # Check Jinja2 block / endblock parity
    $blockOpens = ([regex]::Matches($content, '\{%-?\s*block\s+')).Count
    $blockCloses = ([regex]::Matches($content, '\{%-?\s*endblock\b')).Count
    if ($blockOpens -eq $blockCloses) {
        Report-Pass "Template $($tpl.Name): balanced block/endblock ($blockOpens)"
    } else {
        Report-Fail "Template $($tpl.Name): unbalanced block ($blockOpens) vs endblock ($blockCloses)"
    }

    # Check Jinja2 if / endif parity
    $ifOpens = ([regex]::Matches($content, '\{%-?\s*if\b')).Count
    $ifCloses = ([regex]::Matches($content, '\{%-?\s*endif\b')).Count
    if ($ifOpens -eq $ifCloses) {
        Report-Pass "Template $($tpl.Name): balanced if/endif ($ifOpens)"
    } else {
        Report-Fail "Template $($tpl.Name): unbalanced if ($ifOpens) vs endif ($ifCloses)"
    }

    # Check Jinja2 for / endfor parity
    $forOpens = ([regex]::Matches($content, '\{%-?\s*for\b')).Count
    $forCloses = ([regex]::Matches($content, '\{%-?\s*endfor\b')).Count
    if ($forOpens -eq $forCloses) {
        Report-Pass "Template $($tpl.Name): balanced for/endfor ($forOpens)"
    } else {
        Report-Fail "Template $($tpl.Name): unbalanced for ($forOpens) vs endfor ($forCloses)"
    }

    # Verify static asset filenames referenced via url_for('static', filename=...)
    $staticRefs = [regex]::Matches($content, "url_for\(\s*['""]static['""]\s*,\s*filename\s*=\s*['""]([^'""]+)['""]\s*\)")
    foreach ($m in $staticRefs) {
        $assetRel = $m.Groups[1].Value -replace '/', '\'
        $assetFull = Join-Path (Join-Path $ProjectRoot "static") $assetRel
        if (Test-Path -Path $assetFull -PathType Leaf) {
            Report-Pass "Template $($tpl.Name): static asset exists ($($m.Groups[1].Value))"
        } else {
            Report-Fail "Template $($tpl.Name): missing static asset ($($m.Groups[1].Value))"
        }
    }
}

# Verify base.html, auth.html, and home.html reference style.css and main.js
foreach ($shellName in @("base.html", "auth.html", "home.html")) {
    $shellPath = Join-Path (Join-Path $ProjectRoot "templates") $shellName
    if (Test-Path $shellPath) {
        $shellContent = Get-Content -Path $shellPath -Raw -Encoding UTF8
        if ($shellContent -match "css/style\.css" -and $shellContent -match "js/main\.js") {
            Report-Pass "$shellName references style.css and main.js"
        } else {
            Report-Fail "$shellName missing reference to style.css or main.js"
        }
    }
}

# 3. Check standalone HTML asset references and HTML tag sanity
$StandaloneHtml = Join-Path $ProjectRoot "standalone\index.html"
if (Test-Path $StandaloneHtml) {
    $saContent = Get-Content -Path $StandaloneHtml -Raw -Encoding UTF8
    if ($saContent -match 'href="(\./)?style\.css"' -and $saContent -match 'src="(\./)?app\.js"') {
        Report-Pass "standalone/index.html references style.css and app.js"
    } else {
        Report-Fail "standalone/index.html missing style.css or app.js reference"
    }
    if ($saContent -match '<!DOCTYPE html>' -and $saContent -match '<html' -and $saContent -match '</html>') {
        Report-Pass "standalone/index.html has valid root html structure"
    } else {
        Report-Fail "standalone/index.html missing root html tags"
    }
}

# 4. Check balanced braces/parentheses in CSS & JS files
foreach ($codeRel in @("static\css\style.css", "static\js\main.js", "standalone\style.css", "standalone\app.js")) {
    $codePath = Join-Path $ProjectRoot $codeRel
    if (Test-Path $codePath) {
        Test-BalancedDelimiters -FilePath $codePath -Label $codeRel
    }
}

# 5. Check design palette & typography tokens in both CSS files
foreach ($cssRel in @("static\css\style.css", "standalone\style.css")) {
    $cssPath = Join-Path $ProjectRoot $cssRel
    if (Test-Path $cssPath) {
        $cssText = Get-Content -Path $cssPath -Raw -Encoding UTF8
        $hasPrimary = $cssText -match '(?i)#6C5CE7'
        $hasDark = $cssText -match '\[data-theme="dark"\]'
        $hasFonts = ($cssText -match 'Poppins') -and ($cssText -match 'Inter')
        if ($hasPrimary -and $hasDark -and $hasFonts) {
            Report-Pass "$cssRel includes palette (#6C5CE7), dark theme, and Poppins/Inter typography"
        } else {
            Report-Fail "$cssRel missing palette, dark theme, or typography definitions"
        }
    }
}

# 6. Optional Python syntax check if an executable python interpreter is present
$PythonExe = $null
$PyCmd = Get-Command python -ErrorAction SilentlyContinue
if ($PyCmd -and $PyCmd.Source -notlike "*WindowsApps*") {
    $PythonExe = $PyCmd.Source
}
if ($PythonExe) {
    foreach ($pyRel in @("app.py", "database.py", "security.py", "tests\test_app.py")) {
        $pyPath = Join-Path $ProjectRoot $pyRel
        & $PythonExe -m py_compile $pyPath 2>$null
        if ($LASTEXITCODE -eq 0) {
            Report-Pass "Python syntax valid: $pyRel"
        } else {
            Report-Fail "Python syntax error in: $pyRel"
        }
    }
}

Write-Host "`n=== QA Summary: $PassCount passed, $FailCount failed ===" -ForegroundColor Cyan
if ($FailCount -gt 0) {
    exit 1
}
exit 0
