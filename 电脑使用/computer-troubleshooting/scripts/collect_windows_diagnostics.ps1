#Requires -Version 5.1
<#
.SYNOPSIS
Collect bounded, read-only Windows/GPU/application evidence as JSON.
.DESCRIPTION
No driver/settings changes, application launches, dumps, network access or
recursive disk scans. Starts only a bounded nvidia-smi query if available.
Reports can contain private local paths/messages; keep them outside the repo.
#>
[CmdletBinding()]
param(
    [ValidateRange(1, 1440)]
    [int]$Minutes = 120,
    [ValidateRange(1, 100)]
    [int]$MaxEvents = 24,
    [ValidatePattern('^[A-Za-z0-9_-]+$')]
    [string[]]$ProcessName = @('blender'),
    [ValidateCount(0, 8)]
    [string[]]$AdditionalLogDirectory = @(),
    [string]$OutFile
)

$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') {
    throw 'This collector supports Windows only.'
}

# Resolve output before queries. CreateNew below also protects against races.
$outputPath = $null
if ($OutFile) {
    $outputPath = [IO.Path]::GetFullPath($OutFile)
    if (-not [IO.Directory]::Exists([IO.Path]::GetDirectoryName($outputPath))) {
        throw 'Output parent directory must already exist.'
    }
    if (Test-Path -LiteralPath $outputPath) {
        throw 'Refusing to overwrite an existing diagnostic report.'
    }
}

$started = [DateTimeOffset]::Now
$since = $started.AddMinutes(-$Minutes)
$sinceUtc = $since.UtcDateTime.ToString('yyyy-MM-ddTHH:mm:ss.fffZ')

function Invoke-Probe {
    param([scriptblock]$Read)
    $timer = [Diagnostics.Stopwatch]::StartNew()
    try {
        $items = @(& $Read)
        $status = if ($items.Count) { 'ok' } else { 'empty' }
        return [ordered]@{
            status = $status; duration_ms = $timer.ElapsedMilliseconds
            count = $items.Count; items = $items
        }
    }
    catch {
        if ($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*') {
            return [ordered]@{
                status = 'empty'; duration_ms = $timer.ElapsedMilliseconds
                count = 0; items = @()
            }
        }
        return [ordered]@{
            status = 'unavailable'; duration_ms = $timer.ElapsedMilliseconds
            error_id = $_.FullyQualifiedErrorId; error = $_.Exception.Message
            count = 0; items = @()
        }
    }
}

function Limit-Text {
    param($Value, [int]$Limit = 3000)
    if ($null -eq $Value) { return $null }
    $text = [string]$Value
    if ($text.Length -gt $Limit) { return $text.Substring(0, $Limit) + ' [truncated]' }
    return $text
}

function Convert-Event {
    param($Event)
    [ordered]@{
        time_local = $Event.TimeCreated.ToString('o')
        time_utc = $Event.TimeCreated.ToUniversalTime().ToString('o')
        provider = $Event.ProviderName; id = $Event.Id
        record_id = $Event.RecordId; level = $Event.LevelDisplayName
        message = Limit-Text $Event.Message
        # nvlddmkm Message may be blank; EventData still contains TDR details.
        data = @($Event.Properties | ForEach-Object { Limit-Text $_.Value 1000 })
    }
}

$report = [ordered]@{
    schema_version = 1
    started_local = $started.ToString('o')
    started_utc = $started.UtcDateTime.ToString('o')
    time_zone = [TimeZoneInfo]::Local.Id
    since_local = $since.ToString('o')
    max_events_per_query = $MaxEvents
    process_names = $ProcessName
    scope = 'Read-only snapshot; absence of events is not absence of a fault.'
}

$report.system = Invoke-Probe {
    Get-CimInstance Win32_OperatingSystem | ForEach-Object {
        [ordered]@{
            os = $_.Caption; version = $_.Version; build = $_.BuildNumber
            last_boot_local = $_.LastBootUpTime.ToString('o')
            total_memory_kib = $_.TotalVisibleMemorySize
            free_memory_kib = $_.FreePhysicalMemory
        }
    }
}
# Independent fallback: sandbox-denied CIM must not conceal boot-time evidence.
$report.last_boot_event = Invoke-Probe {
    Get-WinEvent -FilterHashtable @{
        LogName = 'System'; ProviderName = 'Microsoft-Windows-Kernel-General'; Id = 12
    } -MaxEvents 1 | ForEach-Object { Convert-Event $_ }
}
$report.display_devices = Invoke-Probe {
    Get-CimInstance Win32_VideoController | ForEach-Object {
        [ordered]@{
            name = $_.Name; driver_version = $_.DriverVersion
            driver_date = [string]$_.DriverDate; status = $_.Status
        }
    }
}
$report.nvidia_snapshot = Invoke-Probe {
    $command = Get-Command nvidia-smi -CommandType Application -ErrorAction SilentlyContinue
    if (-not $command) { throw 'nvidia-smi is not available; NVIDIA metrics not queried.' }
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $command.Source
    $info.Arguments = '--query-gpu=name,driver_version,temperature.gpu,utilization.gpu,memory.used,memory.total --format=csv,nounits'
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.WindowStyle = [Diagnostics.ProcessWindowStyle]::Hidden
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $query = New-Object Diagnostics.Process
    $query.StartInfo = $info
    try {
        $null = $query.Start()
        $stdout = $query.StandardOutput.ReadToEndAsync()
        $stderr = $query.StandardError.ReadToEndAsync()
        if (-not $query.WaitForExit(6000)) {
            # This object owns only the nvidia-smi process it just created.
            $query.Kill()
            $null = $query.WaitForExit(2000)
            throw 'nvidia-smi exceeded its 6-second query budget.'
        }
        if ($query.ExitCode -ne 0) { throw (Limit-Text $stderr.GetAwaiter().GetResult() 1000) }
        $stdout.GetAwaiter().GetResult() | ConvertFrom-Csv
    }
    finally { $query.Dispose() }
}

$systemXPath = "*[System[TimeCreated[@SystemTime >= '$sinceUtc'] and (Provider[@Name='nvlddmkm'] or Provider[@Name='Display'] or Provider[@Name='Microsoft-Windows-WHEA-Logger'] or (Provider[@Name='Microsoft-Windows-Kernel-Power'] and EventID=41) or Provider[@Name='Microsoft-Windows-WER-SystemErrorReporting'] or EventID=6008)]]"
$report.gpu_hardware_events = Invoke-Probe {
    Get-WinEvent -LogName System -FilterXPath $systemXPath -MaxEvents $MaxEvents |
        ForEach-Object { Convert-Event $_ }
}
$appXPath = "*[System[TimeCreated[@SystemTime >= '$sinceUtc'] and (EventID=1000 or EventID=1001 or EventID=1002 or Provider[@Name='NVIDIA OpenGL Driver'])]]"
$report.application_fault_events = Invoke-Probe {
    Get-WinEvent -LogName Application -FilterXPath $appXPath -MaxEvents $MaxEvents |
        ForEach-Object { Convert-Event $_ }
}
$report.gpu_hardware_events['limit_reached'] = ($report.gpu_hardware_events.count -eq $MaxEvents)
$report.application_fault_events['limit_reached'] = ($report.application_fault_events.count -eq $MaxEvents)

$report.processes = Invoke-Probe {
    foreach ($name in $ProcessName) {
        # Names are restricted by ValidatePattern; do not accept raw WQL here.
        Get-CimInstance Win32_Process -Filter "Name='$name.exe'" | ForEach-Object {
            $entry = $_
            $live = Get-Process -Id $entry.ProcessId -ErrorAction SilentlyContinue
            [ordered]@{
                name = $entry.Name; pid = $entry.ProcessId
                parent_pid = $entry.ParentProcessId
                created_local = $entry.CreationDate.ToString('o')
                is_compilation_worker = $(if ($null -eq $entry.CommandLine) { $null } else { $entry.CommandLine -match '--compilation-subprocess' })
                cpu_seconds = $(if ($live) { $live.CPU } else { $null })
                working_set_bytes = $(if ($live) { $live.WorkingSet64 } else { $null })
                has_main_window = $(if ($live) { $live.MainWindowHandle -ne 0 } else { $null })
                responding_snapshot = $(if ($live) { $live.Responding } else { $null })
            }
        }
    }
}

$logRoots = @($env:TEMP, (Join-Path $env:TEMP 'blender\debug_logs')) + $AdditionalLogDirectory
$report.existing_logs = Invoke-Probe {
    foreach ($root in ($logRoots | Select-Object -Unique)) {
        try {
            if (-not (Test-Path -LiteralPath $root -PathType Container)) {
                [ordered]@{ directory = $root; status = 'missing'; files = @() }
                continue
            }
            $files = @(Get-ChildItem -LiteralPath $root -File -Force |
                Where-Object {
                    $_.Name -like '*.crash.txt' -or
                    $_.Name -in 'blender_debug_output.txt', 'blender_system_info.txt'
                } | Sort-Object LastWriteTime -Descending | Select-Object -First 5)
            $entries = @($files | ForEach-Object {
                $fresh = $_.LastWriteTime -ge $since.LocalDateTime
                $entry = [ordered]@{
                    path = $_.FullName; bytes = $_.Length
                    modified_local = $_.LastWriteTime.ToString('o')
                    within_window = $fresh
                }
                if ($fresh) {
                    try {
                        if ($_.Name -like '*.crash.txt') {
                            $lines = Get-Content -LiteralPath $_.FullName -TotalCount 70
                        }
                        else { $lines = Get-Content -LiteralPath $_.FullName -Tail 70 }
                        $entry.excerpt = Limit-Text ($lines -join "`n") 6000
                        $entry.excerpt_status = 'ok'
                    }
                    catch {
                        $entry.excerpt_status = 'unavailable'
                        $entry.error = $_.Exception.Message
                    }
                }
                $entry
            })
            [ordered]@{
                directory = $root; status = $(if ($files.Count) { 'ok' } else { 'empty' })
                files = $entries
            }
        }
        catch {
            [ordered]@{ directory = $root; status = 'unavailable'; error = $_.Exception.Message; files = @() }
        }
    }
}

$report.finished_local = [DateTimeOffset]::Now.ToString('o')
$json = $report | ConvertTo-Json -Depth 10
if ($outputPath) {
    $stream = [IO.File]::Open($outputPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
    $writer = New-Object IO.StreamWriter($stream, (New-Object Text.UTF8Encoding($false)))
    try { $writer.WriteLine($json) }
    finally { $writer.Dispose() }
    Write-Output $outputPath
}
else { Write-Output $json }
