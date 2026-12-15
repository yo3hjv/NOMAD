Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

$script:port = $null
$script:rxBuffer = New-Object System.Text.StringBuilder
$script:muxDataPaused = $false

# --- Main Form ---
$form = New-Object System.Windows.Forms.Form
$form.Text = "NOMAD TNC Manager (v5.1.2)"
$form.Size = New-Object System.Drawing.Size(900, 580)
$form.MinimumSize = New-Object System.Drawing.Size(860, 540)
$form.StartPosition = "CenterScreen"
$form.Font = New-Object System.Drawing.Font("Segoe UI", 9)

# --- Top Connection Bar ---
$topPanel = New-Object System.Windows.Forms.Panel
$topPanel.Dock = "Top"
$topPanel.Height = 46
$topPanel.Padding = New-Object System.Windows.Forms.Padding(8)
$form.Controls.Add($topPanel)

$lblPort = New-Object System.Windows.Forms.Label
$lblPort.Text = "CLI Port:"
$lblPort.Location = New-Object System.Drawing.Point(10, 14)
$lblPort.AutoSize = $true
$topPanel.Controls.Add($lblPort)

$cmbPort = New-Object System.Windows.Forms.ComboBox
$cmbPort.DropDownStyle = "DropDownList"
$cmbPort.Location = New-Object System.Drawing.Point(66, 10)
$cmbPort.Width = 82
$topPanel.Controls.Add($cmbPort)

$lblBaud = New-Object System.Windows.Forms.Label
$lblBaud.Text = "Baud:"
$lblBaud.Location = New-Object System.Drawing.Point(154, 14)
$lblBaud.AutoSize = $true
$topPanel.Controls.Add($lblBaud)

$cmbBaud = New-Object System.Windows.Forms.ComboBox
$cmbBaud.DropDownStyle = "DropDown"
$cmbBaud.Location = New-Object System.Drawing.Point(190, 10)
$cmbBaud.Width = 78
$cmbBaud.Items.AddRange(@("9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"))
$cmbBaud.Text = "115200"
$topPanel.Controls.Add($cmbBaud)

$btnRefreshPorts = New-Object System.Windows.Forms.Button
$btnRefreshPorts.Text = "Refresh"
$btnRefreshPorts.Location = New-Object System.Drawing.Point(274, 9)
$btnRefreshPorts.Width = 62
$topPanel.Controls.Add($btnRefreshPorts)

$btnConnect = New-Object System.Windows.Forms.Button
$btnConnect.Text = "Connect"
$btnConnect.Location = New-Object System.Drawing.Point(342, 9)
$btnConnect.Width = 80
$topPanel.Controls.Add($btnConnect)

$btnSync = New-Object System.Windows.Forms.Button
$btnSync.Text = "Sync Settings"
$btnSync.Location = New-Object System.Drawing.Point(428, 9)
$btnSync.Width = 94
$btnSync.Enabled = $false
$topPanel.Controls.Add($btnSync)

$btnMux = New-Object System.Windows.Forms.Button
$btnMux.Text = "MUX Bridge"
$btnMux.Location = New-Object System.Drawing.Point(528, 9)
$btnMux.Width = 86
$btnMux.Enabled = $false
$topPanel.Controls.Add($btnMux)

$chkDtr = New-Object System.Windows.Forms.CheckBox
$chkDtr.Text = "DTR"
$chkDtr.Checked = $false
$chkDtr.Location = New-Object System.Drawing.Point(620, 12)
$chkDtr.AutoSize = $true
$topPanel.Controls.Add($chkDtr)

$chkRts = New-Object System.Windows.Forms.CheckBox
$chkRts.Text = "RTS"
$chkRts.Checked = $false
$chkRts.Location = New-Object System.Drawing.Point(670, 12)
$chkRts.AutoSize = $true
$topPanel.Controls.Add($chkRts)

$lblStatus = New-Object System.Windows.Forms.Label
$lblStatus.Text = "Disconnected"
$lblStatus.ForeColor = [System.Drawing.Color]::DarkRed
$lblStatus.Location = New-Object System.Drawing.Point(722, 14)
$lblStatus.AutoSize = $true
$topPanel.Controls.Add($lblStatus)

# --- Tab Control ---
$tabs = New-Object System.Windows.Forms.TabControl
$tabs.Dock = "Fill"
$form.Controls.Add($tabs)
$tabs.BringToFront()

$tabSettings = New-Object System.Windows.Forms.TabPage("Station & Settings")
$tabBbs      = New-Object System.Windows.Forms.TabPage("BBS Manager")
$tabConsole  = New-Object System.Windows.Forms.TabPage("Console & Log")
$tabs.TabPages.AddRange(@($tabSettings, $tabBbs, $tabConsole))

# ==============================================================================
# TAB 1: STATION & SETTINGS
# ==============================================================================
function New-Group([string]$title, [int]$x, [int]$y, [int]$w, [int]$h) {
    $g = New-Object System.Windows.Forms.GroupBox
    $g.Text = $title
    $g.Location = New-Object System.Drawing.Point($x, $y)
    $g.Size = New-Object System.Drawing.Size($w, $h)
    return $g
}

# Group 1: Station Identity
$gStation = New-Group "Station Identity" 12 12 355 110
$tabSettings.Controls.Add($gStation)

$l1 = New-Object System.Windows.Forms.Label; $l1.Text = "MYCALL:"; $l1.Location = New-Object System.Drawing.Point(14, 28); $l1.AutoSize = $true
$txtCall = New-Object System.Windows.Forms.TextBox; $txtCall.Location = New-Object System.Drawing.Point(80, 24); $txtCall.Width = 120; $txtCall.CharacterCasing = "Upper"
$btnSetCall = New-Object System.Windows.Forms.Button; $btnSetCall.Text = "Set"; $btnSetCall.Location = New-Object System.Drawing.Point(210, 23); $btnSetCall.Width = 60

$l2 = New-Object System.Windows.Forms.Label; $l2.Text = "GRID:"; $l2.Location = New-Object System.Drawing.Point(14, 64); $l2.AutoSize = $true
$txtGrid = New-Object System.Windows.Forms.TextBox; $txtGrid.Location = New-Object System.Drawing.Point(80, 60); $txtGrid.Width = 120; $txtGrid.CharacterCasing = "Upper"
$btnSetGrid = New-Object System.Windows.Forms.Button; $btnSetGrid.Text = "Set"; $btnSetGrid.Location = New-Object System.Drawing.Point(210, 59); $btnSetGrid.Width = 60
$gStation.Controls.AddRange(@($l1, $txtCall, $btnSetCall, $l2, $txtGrid, $btnSetGrid))

# Group 2: Modem & USB Mode
$gMode = New-Group "Modem & USB Mode" 380 12 365 110
$tabSettings.Controls.Add($gMode)

$l3 = New-Object System.Windows.Forms.Label; $l3.Text = "Modem:"; $l3.Location = New-Object System.Drawing.Point(14, 28); $l3.AutoSize = $true
$cmbModem = New-Object System.Windows.Forms.ComboBox; $cmbModem.DropDownStyle = "DropDownList"; $cmbModem.Location = New-Object System.Drawing.Point(82, 24); $cmbModem.Width = 130
$cmbModem.Items.AddRange(@("HF", "FM", "2G"))
$btnSetModem = New-Object System.Windows.Forms.Button; $btnSetModem.Text = "Apply"; $btnSetModem.Location = New-Object System.Drawing.Point(222, 23); $btnSetModem.Width = 75

$l4 = New-Object System.Windows.Forms.Label; $l4.Text = "USB Mode:"; $l4.Location = New-Object System.Drawing.Point(14, 64); $l4.AutoSize = $true
$cmbUsb = New-Object System.Windows.Forms.ComboBox; $cmbUsb.DropDownStyle = "DropDownList"; $cmbUsb.Location = New-Object System.Drawing.Point(82, 60); $cmbUsb.Width = 130
$cmbUsb.Items.AddRange(@("RNDIS", "MULTICOM", "MUX"))
$btnSetUsb = New-Object System.Windows.Forms.Button; $btnSetUsb.Text = "Apply (Reboot)"; $btnSetUsb.Location = New-Object System.Drawing.Point(222, 59); $btnSetUsb.Width = 115
$gMode.Controls.AddRange(@($l3, $cmbModem, $btnSetModem, $l4, $cmbUsb, $btnSetUsb))

# Group 3: Standalone & Squelch
$gAuto = New-Group "Standalone & BUSY Squelch" 12 132 355 185
$tabSettings.Controls.Add($gAuto)

$l5 = New-Object System.Windows.Forms.Label; $l5.Text = "AUTOPING:"; $l5.Location = New-Object System.Drawing.Point(14, 28); $l5.AutoSize = $true
$cmbAutoPing = New-Object System.Windows.Forms.ComboBox; $cmbAutoPing.DropDownStyle = "DropDownList"; $cmbAutoPing.Location = New-Object System.Drawing.Point(108, 24); $cmbAutoPing.Width = 100
$cmbAutoPing.Items.AddRange(@("AUTO", "ON", "OFF"))
$btnSetAutoPing = New-Object System.Windows.Forms.Button; $btnSetAutoPing.Text = "Set"; $btnSetAutoPing.Location = New-Object System.Drawing.Point(218, 23); $btnSetAutoPing.Width = 60

$l6 = New-Object System.Windows.Forms.Label; $l6.Text = "UNATTENDED:"; $l6.Location = New-Object System.Drawing.Point(14, 62); $l6.AutoSize = $true
$cmbUnatt = New-Object System.Windows.Forms.ComboBox; $cmbUnatt.DropDownStyle = "DropDownList"; $cmbUnatt.Location = New-Object System.Drawing.Point(108, 58); $cmbUnatt.Width = 100
$cmbUnatt.Items.AddRange(@("OFF", "ON"))
$btnSetUnatt = New-Object System.Windows.Forms.Button; $btnSetUnatt.Text = "Set"; $btnSetUnatt.Location = New-Object System.Drawing.Point(218, 57); $btnSetUnatt.Width = 60

$l7 = New-Object System.Windows.Forms.Label; $l7.Text = "BBS Mode:"; $l7.Location = New-Object System.Drawing.Point(14, 96); $l7.AutoSize = $true
$cmbBbsMode = New-Object System.Windows.Forms.ComboBox; $cmbBbsMode.DropDownStyle = "DropDownList"; $cmbBbsMode.Location = New-Object System.Drawing.Point(108, 92); $cmbBbsMode.Width = 100
$cmbBbsMode.Items.AddRange(@("AUTO", "ON", "OFF"))
$btnSetBbsMode = New-Object System.Windows.Forms.Button; $btnSetBbsMode.Text = "Set"; $btnSetBbsMode.Location = New-Object System.Drawing.Point(218, 91); $btnSetBbsMode.Width = 60

$l8 = New-Object System.Windows.Forms.Label; $l8.Text = "BUSY Gate:"; $l8.Location = New-Object System.Drawing.Point(14, 130); $l8.AutoSize = $true
$cmbBusy = New-Object System.Windows.Forms.ComboBox; $cmbBusy.DropDownStyle = "DropDown"; $cmbBusy.Location = New-Object System.Drawing.Point(108, 126); $cmbBusy.Width = 100
$cmbBusy.Items.AddRange(@("NORM", "TIGHT", "OFF", "-50", "-40", "-35"))
$btnSetBusy = New-Object System.Windows.Forms.Button; $btnSetBusy.Text = "Set"; $btnSetBusy.Location = New-Object System.Drawing.Point(218, 125); $btnSetBusy.Width = 60
$gAuto.Controls.AddRange(@($l5, $cmbAutoPing, $btnSetAutoPing, $l6, $cmbUnatt, $btnSetUnatt, $l7, $cmbBbsMode, $btnSetBbsMode, $l8, $cmbBusy, $btnSetBusy))

# Group 4: Timers & Audio Gains
$gTimers = New-Group "Timers & Audio Gains" 380 132 365 185
$tabSettings.Controls.Add($gTimers)

$l9 = New-Object System.Windows.Forms.Label; $l9.Text = "BEACON (min):"; $l9.Location = New-Object System.Drawing.Point(14, 28); $l9.AutoSize = $true
$numBeacon = New-Object System.Windows.Forms.NumericUpDown; $numBeacon.Location = New-Object System.Drawing.Point(116, 25); $numBeacon.Width = 70; $numBeacon.Maximum = 1440
$btnSetBeacon = New-Object System.Windows.Forms.Button; $btnSetBeacon.Text = "Set"; $btnSetBeacon.Location = New-Object System.Drawing.Point(194, 24); $btnSetBeacon.Width = 55
$btnTxBeacon = New-Object System.Windows.Forms.Button; $btnTxBeacon.Text = "TX Now"; $btnTxBeacon.Location = New-Object System.Drawing.Point(256, 24); $btnTxBeacon.Width = 75

$l10 = New-Object System.Windows.Forms.Label; $l10.Text = "BCAST (min):"; $l10.Location = New-Object System.Drawing.Point(14, 62); $l10.AutoSize = $true
$numBcast = New-Object System.Windows.Forms.NumericUpDown; $numBcast.Location = New-Object System.Drawing.Point(116, 59); $numBcast.Width = 70; $numBcast.Maximum = 1440
$btnSetBcast = New-Object System.Windows.Forms.Button; $btnSetBcast.Text = "Set"; $btnSetBcast.Location = New-Object System.Drawing.Point(194, 58); $btnSetBcast.Width = 55
$btnTxBcast = New-Object System.Windows.Forms.Button; $btnTxBcast.Text = "TX Now"; $btnTxBcast.Location = New-Object System.Drawing.Point(256, 58); $btnTxBcast.Width = 75

$l11 = New-Object System.Windows.Forms.Label; $l11.Text = "GAIN IN (0..20):"; $l11.Location = New-Object System.Drawing.Point(14, 98); $l11.AutoSize = $true
$numGainIn = New-Object System.Windows.Forms.NumericUpDown; $numGainIn.Location = New-Object System.Drawing.Point(116, 95); $numGainIn.Width = 70; $numGainIn.Minimum = 0; $numGainIn.Maximum = 20; $numGainIn.Value = 7
$btnSetGainIn = New-Object System.Windows.Forms.Button; $btnSetGainIn.Text = "Set"; $btnSetGainIn.Location = New-Object System.Drawing.Point(194, 94); $btnSetGainIn.Width = 55

$l12 = New-Object System.Windows.Forms.Label; $l12.Text = "GAIN OUT (0..20):"; $l12.Location = New-Object System.Drawing.Point(14, 132); $l12.AutoSize = $true
$numGainOut = New-Object System.Windows.Forms.NumericUpDown; $numGainOut.Location = New-Object System.Drawing.Point(116, 129); $numGainOut.Width = 70; $numGainOut.Minimum = 0; $numGainOut.Maximum = 20; $numGainOut.Value = 3
$btnSetGainOut = New-Object System.Windows.Forms.Button; $btnSetGainOut.Text = "Set"; $btnSetGainOut.Location = New-Object System.Drawing.Point(194, 128); $btnSetGainOut.Width = 55
$btnSaveGain = New-Object System.Windows.Forms.Button; $btnSaveGain.Text = "Save Gains"; $btnSaveGain.Location = New-Object System.Drawing.Point(256, 94); $btnSaveGain.Size = New-Object System.Drawing.Size(75, 58)

$gTimers.Controls.AddRange(@($l9, $numBeacon, $btnSetBeacon, $btnTxBeacon, $l10, $numBcast, $btnSetBcast, $btnTxBcast, $l11, $numGainIn, $btnSetGainIn, $l12, $numGainOut, $btnSetGainOut, $btnSaveGain))

# Group 5: Broadcast Message & Quick Actions
$gQuick = New-Group "Broadcast Text & Quick Actions" 12 325 733 115
$tabSettings.Controls.Add($gQuick)

$l13 = New-Object System.Windows.Forms.Label; $l13.Text = "BCAST MSG:"; $l13.Location = New-Object System.Drawing.Point(14, 28); $l13.AutoSize = $true
$txtBcastMsg = New-Object System.Windows.Forms.TextBox; $txtBcastMsg.Location = New-Object System.Drawing.Point(100, 24); $txtBcastMsg.Width = 520; $txtBcastMsg.MaxLength = 128
$btnSetBcastMsg = New-Object System.Windows.Forms.Button; $btnSetBcastMsg.Text = "Save Msg"; $btnSetBcastMsg.Location = New-Object System.Drawing.Point(628, 23); $btnSetBcastMsg.Width = 90

$btnShowLog = New-Object System.Windows.Forms.Button; $btnShowLog.Text = "SHOWLOG"; $btnShowLog.Location = New-Object System.Drawing.Point(14, 66); $btnShowLog.Width = 95
$btnCwid    = New-Object System.Windows.Forms.Button; $btnCwid.Text = "CWID"; $btnCwid.Location = New-Object System.Drawing.Point(116, 66); $btnCwid.Width = 80
$btnStatus  = New-Object System.Windows.Forms.Button; $btnStatus.Text = "Status (S)"; $btnStatus.Location = New-Object System.Drawing.Point(204, 66); $btnStatus.Width = 85
$btnNet     = New-Object System.Windows.Forms.Button; $btnNet.Text = "NET"; $btnNet.Location = New-Object System.Drawing.Point(296, 66); $btnNet.Width = 75
$gQuick.Controls.AddRange(@($l13, $txtBcastMsg, $btnSetBcastMsg, $btnShowLog, $btnCwid, $btnStatus, $btnNet))

# ==============================================================================
# TAB 2: BBS MANAGER
# ==============================================================================
$btnBbsRefresh = New-Object System.Windows.Forms.Button; $btnBbsRefresh.Text = "Refresh List"; $btnBbsRefresh.Location = New-Object System.Drawing.Point(12, 12); $btnBbsRefresh.Width = 100
$btnBbsRead    = New-Object System.Windows.Forms.Button; $btnBbsRead.Text = "Read Selected"; $btnBbsRead.Location = New-Object System.Drawing.Point(118, 12); $btnBbsRead.Width = 105
$btnBbsDel     = New-Object System.Windows.Forms.Button; $btnBbsDel.Text = "Delete Selected"; $btnBbsDel.Location = New-Object System.Drawing.Point(229, 12); $btnBbsDel.Width = 110
$btnBbsClear   = New-Object System.Windows.Forms.Button; $btnBbsClear.Text = "Clear All"; $btnBbsClear.Location = New-Object System.Drawing.Point(650, 12); $btnBbsClear.Width = 95; $btnBbsClear.ForeColor = [System.Drawing.Color]::DarkRed

$lstBbs = New-Object System.Windows.Forms.ListBox
$lstBbs.Location = New-Object System.Drawing.Point(12, 44)
$lstBbs.Size = New-Object System.Drawing.Size(733, 120)
$lstBbs.Font = New-Object System.Drawing.Font("Consolas", 9)

$txtBbsBody = New-Object System.Windows.Forms.TextBox
$txtBbsBody.Location = New-Object System.Drawing.Point(12, 172)
$txtBbsBody.Size = New-Object System.Drawing.Size(733, 125)
$txtBbsBody.Multiline = $true
$txtBbsBody.ReadOnly = $true
$txtBbsBody.ScrollBars = "Vertical"
$txtBbsBody.Font = New-Object System.Drawing.Font("Consolas", 9)

$gPost = New-Group "Post New BBS Message" 12 304 733 140
$lbTo = New-Object System.Windows.Forms.Label; $lbTo.Text = "To:"; $lbTo.Location = New-Object System.Drawing.Point(14, 28); $lbTo.AutoSize = $true
$txtPostTo = New-Object System.Windows.Forms.TextBox; $txtPostTo.Location = New-Object System.Drawing.Point(70, 24); $txtPostTo.Width = 120; $txtPostTo.Text = "ALL"; $txtPostTo.CharacterCasing = "Upper"
$lbSubj = New-Object System.Windows.Forms.Label; $lbSubj.Text = "Subject:"; $lbSubj.Location = New-Object System.Drawing.Point(205, 28); $lbSubj.AutoSize = $true
$txtPostSubj = New-Object System.Windows.Forms.TextBox; $txtPostSubj.Location = New-Object System.Drawing.Point(260, 24); $txtPostSubj.Width = 350
$btnPost = New-Object System.Windows.Forms.Button; $btnPost.Text = "Post Message"; $btnPost.Location = New-Object System.Drawing.Point(620, 23); $btnPost.Width = 100
$lbMsg = New-Object System.Windows.Forms.Label; $lbMsg.Text = "Body:"; $lbMsg.Location = New-Object System.Drawing.Point(14, 62); $lbMsg.AutoSize = $true
$txtPostBody = New-Object System.Windows.Forms.TextBox; $txtPostBody.Location = New-Object System.Drawing.Point(70, 58); $txtPostBody.Size = New-Object System.Drawing.Size(650, 70); $txtPostBody.Multiline = $true
$gPost.Controls.AddRange(@($lbTo, $txtPostTo, $lbSubj, $txtPostSubj, $btnPost, $lbMsg, $txtPostBody))

$tabBbs.Controls.AddRange(@($btnBbsRefresh, $btnBbsRead, $btnBbsDel, $btnBbsClear, $lstBbs, $txtBbsBody, $gPost))

# ==============================================================================
# TAB 3: CONSOLE & LOG
# ==============================================================================
$txtConsole = New-Object System.Windows.Forms.TextBox
$txtConsole.Location = New-Object System.Drawing.Point(12, 12)
$txtConsole.Size = New-Object System.Drawing.Size(733, 390)
$txtConsole.Multiline = $true
$txtConsole.ReadOnly = $true
$txtConsole.ScrollBars = "Vertical"
$txtConsole.Font = New-Object System.Drawing.Font("Consolas", 9)

$txtRawCmd = New-Object System.Windows.Forms.TextBox
$txtRawCmd.Location = New-Object System.Drawing.Point(12, 412)
$txtRawCmd.Width = 360
$btnRawSend = New-Object System.Windows.Forms.Button; $btnRawSend.Text = "Send"; $btnRawSend.Location = New-Object System.Drawing.Point(378, 411); $btnRawSend.Width = 66
$btnDbgOn   = New-Object System.Windows.Forms.Button; $btnDbgOn.Text = "DBG ON"; $btnDbgOn.Location = New-Object System.Drawing.Point(450, 411); $btnDbgOn.Width = 72
$btnDbgOff  = New-Object System.Windows.Forms.Button; $btnDbgOff.Text = "DBG OFF"; $btnDbgOff.Location = New-Object System.Drawing.Point(528, 411); $btnDbgOff.Width = 74
$btnCopyLog = New-Object System.Windows.Forms.Button; $btnCopyLog.Text = "Copy All"; $btnCopyLog.Location = New-Object System.Drawing.Point(608, 411); $btnCopyLog.Width = 78
$btnClearLog = New-Object System.Windows.Forms.Button; $btnClearLog.Text = "Clear"; $btnClearLog.Location = New-Object System.Drawing.Point(692, 411); $btnClearLog.Width = 64
$tabConsole.Controls.AddRange(@($txtConsole, $txtRawCmd, $btnRawSend, $btnDbgOn, $btnDbgOff, $btnCopyLog, $btnClearLog))

# ==============================================================================
# SERIAL HELPERS & PARSERS
# ==============================================================================
$script:readingBbsList = $false
$script:readingBbsMsg = $false
$script:bbsMsgLines = New-Object System.Collections.Generic.List[string]

function Refresh-Ports {
    $cur = $cmbPort.SelectedItem
    $cmbPort.Items.Clear()
    $ports = [System.IO.Ports.SerialPort]::GetPortNames() |
        Select-Object -Unique |
        Sort-Object { if ($_ -match '(\d+)') { [int]$Matches[1] } else { 9999 } }
    foreach ($p in $ports) { $cmbPort.Items.Add($p) | Out-Null }
    if ($cur -and $cmbPort.Items.Contains($cur)) {
        $cmbPort.SelectedItem = $cur
    } elseif ($cmbPort.Items.Count -gt 0) {
        $cmbPort.SelectedIndex = 0
    }
}

$script:muxActive = $false
$script:cobsRx = New-Object System.Collections.Generic.List[byte]
$script:muxTxSeq = [byte[]]@(0, 0, 0, 0, 0, 0)
$script:muxLastKa = [DateTime]::UtcNow
$script:tcpListeners = @{}
$script:tcpClients = @{}
$script:tcpPortToCh = @{ 8300 = 1; 8301 = 2; 8302 = 3; 8100 = 3 }

function Get-Crc8([byte[]]$data, [int]$len) {
    [byte]$crc = 0
    for ($i = 0; $i -lt $len; $i++) {
        $crc = $crc -bxor $data[$i]
        for ($b = 0; $b -lt 8; $b++) {
            if (($crc -band 0x80) -ne 0) { $crc = [byte]((($crc -shl 1) -bxor 0x07) -band 0xFF) }
            else { $crc = [byte](($crc -shl 1) -band 0xFF) }
        }
    }
    return $crc
}

function Encode-Cobs([byte[]]$data) {
    $out = New-Object System.Collections.Generic.List[byte]
    $out.Add(0)
    $codeIdx = 0
    [byte]$code = 1
    foreach ($b in $data) {
        if ($b -eq 0) {
            $out[$codeIdx] = $code
            $codeIdx = $out.Count
            $out.Add(0)
            $code = 1
        } else {
            $out.Add($b)
            $code++
            if ($code -eq 0xFF) {
                $out[$codeIdx] = $code
                $codeIdx = $out.Count
                $out.Add(0)
                $code = 1
            }
        }
    }
    $out[$codeIdx] = $code
    return ,($out.ToArray())
}

function Decode-Cobs([byte[]]$data) {
    $out = New-Object System.Collections.Generic.List[byte]
    $idx = 0; $n = $data.Length
    while ($idx -lt $n) {
        [byte]$code = $data[$idx]
        if ($code -eq 0) { return $null }
        $idx++
        for ($i = 1; $i -lt $code; $i++) {
            if ($idx -ge $n) { return $null }
            $out.Add($data[$idx]); $idx++
        }
        if ($code -lt 0xFF -and $idx -lt $n) { $out.Add(0) }
    }
    return ,($out.ToArray())
}

function Send-MuxChunk([byte]$ch, [byte]$flags, [byte[]]$chunk) {
    if (-not ($script:port -and $script:port.IsOpen)) { return }
    [byte]$seq = 0
    if ($ch -lt 6) {
        $seq = $script:muxTxSeq[$ch]
        $script:muxTxSeq[$ch] = [byte](($seq + 1) -band 0xFF)
    }
    $cLen = if ($chunk) { $chunk.Length } else { 0 }
    $raw = New-Object byte[] (3 + $cLen + 1)
    $raw[0] = $ch; $raw[1] = $seq; $raw[2] = $flags
    if ($cLen -gt 0) { [Array]::Copy($chunk, 0, $raw, 3, $cLen) }
    $raw[3 + $cLen] = Get-Crc8 $raw (3 + $cLen)
    $enc = Encode-Cobs $raw
    $pkt = New-Object byte[] ($enc.Length + 1)
    [Array]::Copy($enc, 0, $pkt, 0, $enc.Length)
    $pkt[$enc.Length] = 0
    $script:port.Write($pkt, 0, $pkt.Length)
}

function Send-MuxFrame([byte]$ch, [byte[]]$payload) {
    if (-not $payload -or $payload.Length -eq 0) {
        Send-MuxChunk $ch 0x05 $null
        return
    }
    $offset = 0; $total = $payload.Length
    while ($offset -lt $total) {
        $take = [Math]::Min(240, $total - $offset)
        $chunk = New-Object byte[] $take
        [Array]::Copy($payload, $offset, $chunk, 0, $take)
        [byte]$flags = 0
        if ($offset -eq 0) { $flags = $flags -bor 0x01 }
        if ($offset + $take -lt $total) { $flags = $flags -bor 0x02 } else { $flags = $flags -bor 0x04 }
        Send-MuxChunk $ch $flags $chunk
        $offset += $take
    }
}

function Send-TcpBytes([int]$tcpPort, [byte[]]$bytes) {
    $c = $script:tcpClients[$tcpPort]
    if ($c -and $c.Connected) {
        try { $c.GetStream().Write($bytes, 0, $bytes.Length) } catch { }
    }
}

function Start-MuxBridge {
    if (-not ($script:port -and $script:port.IsOpen) -or $script:muxActive) { return }
    $chkDtr.Checked = $true
    $script:port.DtrEnable = $true
    $script:cobsRx.Clear()
    $script:rxBuffer.Clear() | Out-Null
    $script:muxActive = $true
    $script:muxDataPaused = $false
    $script:muxLastKa = [DateTime]::UtcNow
    $timer.Interval = 15
    $btnMux.Text = "Stop MUX"
    $lblStatus.Text = "MUX Bridge ($($cmbPort.SelectedItem))"
    $lblStatus.ForeColor = [System.Drawing.Color]::Blue
    foreach ($p in @(8300, 8301, 8302, 8100)) {
        try {
            $l = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $p)
            $l.Start()
            $script:tcpListeners[$p] = $l
        } catch {
            $txtConsole.AppendText("[MUX TCP :$p] Bind error: $($_.Exception.Message)`r`n")
        }
    }
    Send-MuxFrame 0x00 ([byte[]]@(0x01))
    $txtConsole.AppendText("[MUX] Bridge started: 127.0.0.1:8300/8301/8302/8100 (CH 0x04 CLI active)`r`n")
}

function Stop-MuxBridge {
    if (-not $script:muxActive) { return }
    try { Send-MuxFrame 0x00 ([byte[]]@(0x03)) } catch { }
    $script:muxActive = $false
    $script:muxDataPaused = $false
    $timer.Interval = 50
    foreach ($k in @($script:tcpClients.Keys)) {
        try { $script:tcpClients[$k].Close() } catch { }
    }
    $script:tcpClients.Clear()
    foreach ($k in @($script:tcpListeners.Keys)) {
        try { $script:tcpListeners[$k].Stop() } catch { }
    }
    $script:tcpListeners.Clear()
    $btnMux.Text = "MUX Bridge"
    if ($script:port -and $script:port.IsOpen) {
        $lblStatus.Text = "Connected ($($cmbPort.SelectedItem))"
        $lblStatus.ForeColor = [System.Drawing.Color]::DarkGreen
    }
    $txtConsole.AppendText("[MUX] Bridge stopped -> CLI mode`r`n")
}

function Send-Cli([string]$cmd) {
    if ($script:port -and $script:port.IsOpen) {
        try {
            if ($script:muxActive) {
                Send-MuxFrame 0x04 ([System.Text.Encoding]::UTF8.GetBytes($cmd + "`n"))
            } else {
                $script:port.Write($cmd + "`n")
            }
            $txtConsole.AppendText("> $cmd`r`n")
        } catch {
            $txtConsole.AppendText("[TX Error/Timeout] $($_.Exception.Message)`r`n")
        }
    } else {
        [System.Windows.Forms.MessageBox]::Show("Please connect to the NOMAD CLI COM port first.", "Not Connected")
    }
}

function Process-Line([string]$line) {
    $txtConsole.AppendText("$line`r`n")

    # Parse boot banner lines (if Teensy reboots while connected)
    if ($line -match 'Station\s*:\s*(\S+).*Grid:\s*(\S+)') {
        $txtCall.Text = $Matches[1]
        $txtGrid.Text = $Matches[2]
    }
    if ($line -match 'Mode\s*:\s*(HF|FM|2G)\b.*USB:\s*(RNDIS|MULTICOM)') {
        $cmbModem.SelectedItem = $Matches[1]
        $cmbUsb.SelectedItem = $Matches[2]
    }
    if ($line -match 'AUTOPING=(ON|OFF|AUTO)') { $cmbAutoPing.SelectedItem = $Matches[1] }
    if ($line -match 'UNATTENDED=(ON|OFF)')     { $cmbUnatt.SelectedItem = $Matches[1] }
    if ($line -match 'BBS=(ON|OFF|AUTO)')       { $cmbBbsMode.SelectedItem = $Matches[1] }
    if ($line -match 'BEACON=(\d+)\s*min.*BCAST=(\d+)\s*min.*BUSY=(-?\d+|OFF)') {
        $numBeacon.Value = [Math]::Min(1440, [int]$Matches[1])
        $numBcast.Value  = [Math]::Min(1440, [int]$Matches[2])
        $b = $Matches[3]
        if ($b -eq "-46") { $cmbBusy.Text = "NORM" }
        elseif ($b -eq "-32") { $cmbBusy.Text = "TIGHT" }
        else { $cmbBusy.Text = $b }
    }
    if ($line -match 'GAIN IN\s+(\d+)\s*/\s*OUT\s+(\d+)') {
        $numGainIn.Value  = [Math]::Max(0, [Math]::Min(20, [int]$Matches[1]))
        $numGainOut.Value = [Math]::Max(0, [Math]::Min(20, [int]$Matches[2]))
    }

    # Parse individual CLI getter responses
    if ($line -match '^\[STATION\]\s+MYCALL\s*=\s*(\S+)') {
        $txtCall.Text = $Matches[1]
    }
    if ($line -match '^\[STATION\]\s+GRID\s*=\s*(\S+)') {
        $txtGrid.Text = ($Matches[1] -replace '\(unset\)', '')
    }
    if ($line -match '^\[MODE\]\s+Modem:\s*(HF|FM|2G)\s*\|\s*(?:USB|Transport):\s*(RNDIS|MULTICOM|Multi-COM|Serial MUX|MUX)') {
        $cmbModem.SelectedItem = $Matches[1]
        $t = $Matches[2]
        if ($t -match 'MUX') { $cmbUsb.SelectedItem = "MUX" }
        elseif ($t -match 'MULTI') { $cmbUsb.SelectedItem = "MULTICOM" }
        else { $cmbUsb.SelectedItem = "RNDIS" }
    }
    if ($line -match '^\[AUTOPING\]\s+(ON|OFF|AUTO)\b') {
        $cmbAutoPing.SelectedItem = $Matches[1]
    }
    if ($line -match '^\[UNATTENDED\]\s+(ON|OFF)\b') {
        $cmbUnatt.SelectedItem = $Matches[1]
    }
    if ($line -match '^\[BBS\]\s+(ON|OFF|AUTO)\b') {
        $cmbBbsMode.SelectedItem = $Matches[1]
    }
    if ($line -match '^\[BUSY\]\s+(NORM|TIGHT|OFF|CUSTOM)\b') {
        if ($Matches[1] -eq "CUSTOM" -and $line -match '\((-?\d+)\s*dBFS\)') {
            $cmbBusy.Text = $Matches[1]
        } else {
            $cmbBusy.Text = $Matches[1]
        }
    }
    if ($line -match '^\[GAIN\]\s+IN\s+(\d+).*OUT\s+(\d+)') {
        $numGainIn.Value  = [Math]::Max(0, [Math]::Min(20, [int]$Matches[1]))
        $numGainOut.Value = [Math]::Max(0, [Math]::Min(20, [int]$Matches[2]))
    }

    # Parse BBS LIST
    if ($line -match '^--- BBS Messages ---') {
        $script:readingBbsList = $true
        $lstBbs.Items.Clear()
        return
    }
    if ($script:readingBbsList) {
        if ($line -match '^--- Total:') {
            $script:readingBbsList = $false
            if ($lstBbs.Items.Count -eq 0) {
                $lstBbs.Items.Add("(empty - 0 messages)") | Out-Null
            }
        } elseif ($line.Trim() -ne "(empty)" -and $line.Trim().Length -gt 0) {
            $lstBbs.Items.Add($line.Trim()) | Out-Null
        }
        return
    }

    # Parse BBS READ
    if ($line -match '^--- #\d+ ') {
        $script:readingBbsMsg = $true
        $script:bbsMsgLines.Clear()
        $script:bbsMsgLines.Add($line)
        return
    }
    if ($script:readingBbsMsg) {
        if ($line -match '^--- End ---') {
            $script:readingBbsMsg = $false
            $txtBbsBody.Text = ($script:bbsMsgLines -join "`r`n")
        } else {
            $script:bbsMsgLines.Add($line)
        }
    }
}

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 50
$timer.Add_Tick({
    if ($script:port -and $script:port.IsOpen) {
        try {
            $avail = $script:port.BytesToRead
            if ($avail -gt 0) {
                if ($script:muxActive) {
                    $buf = New-Object byte[] $avail
                    $n = $script:port.Read($buf, 0, $avail)
                    for ($i = 0; $i -lt $n; $i++) {
                        [byte]$b = $buf[$i]
                        if ($b -eq 0) {
                            if ($script:cobsRx.Count -gt 0) {
                                $dec = Decode-Cobs ($script:cobsRx.ToArray())
                                $script:cobsRx.Clear()
                                if ($dec -and $dec.Length -ge 4 -and (Get-Crc8 $dec ($dec.Length - 1)) -eq $dec[$dec.Length - 1]) {
                                    $ch = $dec[0]
                                    if ($ch -eq 0x00) {
                                        if ($dec.Length -ge 7 -and $dec[3] -eq 0x06) {
                                            $credit = [int]$dec[4] -bor ([int]$dec[5] -shl 8)
                                            $paused = ($credit -eq 0)
                                            if ($paused -ne $script:muxDataPaused) {
                                                $script:muxDataPaused = $paused
                                                $stateStr = if ($paused) { "PAUSED" } else { "RESUMED" }
                                                $txtConsole.AppendText("[MUX] DATA flow $stateStr (credit=$credit)`r`n")
                                            }
                                        }
                                        continue
                                    }
                                    $pLen = $dec.Length - 4
                                    $pay = New-Object byte[] $pLen
                                    if ($pLen -gt 0) { [Array]::Copy($dec, 3, $pay, 0, $pLen) }
                                    if ($ch -eq 0x04) {
                                        $script:rxBuffer.Append([System.Text.Encoding]::UTF8.GetString($pay)) | Out-Null
                                        $text = $script:rxBuffer.ToString()
                                        while (($idx = $text.IndexOf("`n")) -ge 0) {
                                            $line = $text.Substring(0, $idx).TrimEnd("`r")
                                            $text = $text.Substring($idx + 1)
                                            Process-Line $line
                                        }
                                        $script:rxBuffer.Clear() | Out-Null
                                        $script:rxBuffer.Append($text) | Out-Null
                                    } elseif ($ch -eq 0x01) {
                                        Send-TcpBytes 8300 $pay
                                    } elseif ($ch -eq 0x02) {
                                        Send-TcpBytes 8301 $pay
                                    } elseif ($ch -eq 0x03) {
                                        Send-TcpBytes 8302 $pay
                                        Send-TcpBytes 8100 $pay
                                    }
                                }
                            }
                        } else {
                            $script:cobsRx.Add($b)
                        }
                    }
                } else {
                    $chunk = $script:port.ReadExisting()
                    $script:rxBuffer.Append($chunk) | Out-Null
                    $text = $script:rxBuffer.ToString()
                    while (($idx = $text.IndexOf("`n")) -ge 0) {
                        $line = $text.Substring(0, $idx).TrimEnd("`r")
                        $text = $text.Substring($idx + 1)
                        Process-Line $line
                    }
                    $script:rxBuffer.Clear() | Out-Null
                    $script:rxBuffer.Append($text) | Out-Null
                }
            }
            if ($script:muxActive) {
                # 1. Accept pending TCP clients & pump RX -> MUX
                foreach ($p in @(8300, 8301, 8302, 8100)) {
                    $l = $script:tcpListeners[$p]
                    if ($l -and $l.Pending()) {
                        $c = $l.AcceptTcpClient()
                        $c.NoDelay = $true
                        $old = $script:tcpClients[$p]
                        if ($old) { try { $old.Close() } catch { } }
                        $script:tcpClients[$p] = $c
                        if ($p -eq 8301) { $script:muxDataPaused = $false }
                        Send-MuxFrame 0x00 ([byte[]]@(0x04, ($p -band 0xFF), (($p -shr 8) -band 0xFF)))
                        $txtConsole.AppendText("[MUX TCP :$p] Client connected`r`n")
                    }
                    $c = $script:tcpClients[$p]
                    if ($c) {
                        $availTcp = $c.Available
                        if ($availTcp -gt 0) {
                            if (-not ($p -eq 8301 -and $script:muxDataPaused)) {
                                $tbuf = New-Object byte[] ([Math]::Min(2048, $availTcp))
                                $rn = $c.GetStream().Read($tbuf, 0, $tbuf.Length)
                                if ($rn -gt 0) {
                                    if ($rn -lt $tbuf.Length) { $sub = New-Object byte[] $rn; [Array]::Copy($tbuf, 0, $sub, 0, $rn); $tbuf = $sub }
                                    Send-MuxFrame ([byte]$script:tcpPortToCh[$p]) $tbuf
                                }
                            }
                        } elseif (-not $c.Connected -or ($c.Client.Poll(0, [System.Net.Sockets.SelectMode]::SelectRead) -and $c.Available -eq 0)) {
                            try { $c.Close() } catch { }
                            $script:tcpClients.Remove($p)
                            Send-MuxFrame 0x00 ([byte[]]@(0x05, ($p -band 0xFF), (($p -shr 8) -band 0xFF)))
                            $txtConsole.AppendText("[MUX TCP :$p] Client disconnected`r`n")
                        }
                    }
                }
                # 2. Keepalive every 1 s
                if (([DateTime]::UtcNow - $script:muxLastKa).TotalMilliseconds -ge 1000) {
                    $script:muxLastKa = [DateTime]::UtcNow
                    Send-MuxFrame 0x00 ([byte[]]@(0x02))
                }
            }
        } catch {
            # Port disconnected
        }
    }
})
$timer.Start()

# --- Button Handlers ---
$chkDtr.Add_CheckedChanged({
    if ($script:port -and $script:port.IsOpen) { $script:port.DtrEnable = $chkDtr.Checked }
})
$chkRts.Add_CheckedChanged({
    if ($script:port -and $script:port.IsOpen) { $script:port.RtsEnable = $chkRts.Checked }
})

$btnRefreshPorts.Add_Click({ Refresh-Ports })

function Sync-AllSettings {
    foreach ($c in @("MYCALL", "GRID", "MODE", "AUTOPING", "UNATTENDED", "BBS", "BUSY", "GAIN GET", "BBS LIST")) {
        Send-Cli $c
        [System.Windows.Forms.Application]::DoEvents()
        Start-Sleep -Milliseconds 35
    }
}

$btnConnect.Add_Click({
    if ($script:port -and $script:port.IsOpen) {
        Stop-MuxBridge
        $script:port.Close()
        $script:port.Dispose()
        $script:port = $null
        $btnConnect.Text = "Connect"
        $btnSync.Enabled = $false
        $btnMux.Enabled = $false
        $lblStatus.Text = "Disconnected"
        $lblStatus.ForeColor = [System.Drawing.Color]::DarkRed
    } else {
        $pName = $cmbPort.SelectedItem
        if (-not $pName) { return }
        [int]$baud = 0
        if (-not [int]::TryParse($cmbBaud.Text.Trim(), [ref]$baud) -or $baud -le 0) {
            [System.Windows.Forms.MessageBox]::Show("Enter a valid positive integer baudrate (e.g. 9600, 115200).", "Invalid Baudrate")
            return
        }
        try {
            $sp = New-Object System.IO.Ports.SerialPort($pName, $baud)
            $sp.Handshake = [System.IO.Ports.Handshake]::None
            $sp.WriteTimeout = 500
            $sp.ReadTimeout = 500
            $sp.DtrEnable = $chkDtr.Checked
            $sp.RtsEnable = $chkRts.Checked
            $sp.Open()
            $script:port = $sp
            $btnConnect.Text = "Disconnect"
            $btnSync.Enabled = $true
            $btnMux.Enabled = $true
            $lblStatus.Text = "Connected ($pName @ $baud)"
            $lblStatus.ForeColor = [System.Drawing.Color]::DarkGreen
            Sync-AllSettings
        } catch {
            [System.Windows.Forms.MessageBox]::Show($_.Exception.Message, "Connection Error")
        }
    }
})

$btnMux.Add_Click({
    if ($script:muxActive) { Stop-MuxBridge } else { Start-MuxBridge }
})

$btnSync.Add_Click({ Sync-AllSettings })
$btnSetCall.Add_Click({ if ($txtCall.Text.Trim()) { Send-Cli ("MYCALL " + $txtCall.Text.Trim()) } })
$btnSetGrid.Add_Click({ if ($txtGrid.Text.Trim()) { Send-Cli ("GRID " + $txtGrid.Text.Trim()) } })
$btnSetModem.Add_Click({ if ($cmbModem.SelectedItem) { Send-Cli ("MODE " + $cmbModem.SelectedItem) } })
$btnSetUsb.Add_Click({
    if ($cmbUsb.SelectedItem) {
        $res = [System.Windows.Forms.MessageBox]::Show("Changing USB mode will reboot NOMAD. Continue?", "Confirm", "YesNo")
        if ($res -eq "Yes") { Send-Cli ("MODE " + $cmbUsb.SelectedItem) }
    }
})
$btnSetAutoPing.Add_Click({ if ($cmbAutoPing.SelectedItem) { Send-Cli ("AUTOPING " + $cmbAutoPing.SelectedItem) } })
$btnSetUnatt.Add_Click({ if ($cmbUnatt.SelectedItem) { Send-Cli ("UNATTENDED " + $cmbUnatt.SelectedItem) } })
$btnSetBbsMode.Add_Click({ if ($cmbBbsMode.SelectedItem) { Send-Cli ("BBS " + $cmbBbsMode.SelectedItem) } })
$btnSetBusy.Add_Click({ if ($cmbBusy.Text.Trim()) { Send-Cli ("BUSY " + $cmbBusy.Text.Trim()) } })

$btnSetBeacon.Add_Click({ Send-Cli ("BEACON INT " + $numBeacon.Value) })
$btnTxBeacon.Add_Click({ Send-Cli "BEACON" })
$btnSetBcast.Add_Click({ Send-Cli ("BCAST INT " + $numBcast.Value) })
$btnTxBcast.Add_Click({ Send-Cli "BCAST" })
$btnSetGainIn.Add_Click({ Send-Cli ("GAIN IN " + $numGainIn.Value) })
$btnSetGainOut.Add_Click({ Send-Cli ("GAIN OUT " + $numGainOut.Value) })
$btnSaveGain.Add_Click({ Send-Cli "GAIN SAVE" })
$btnSetBcastMsg.Add_Click({ if ($txtBcastMsg.Text.Trim()) { Send-Cli ("BCAST MSG " + $txtBcastMsg.Text.Trim()) } })

$btnShowLog.Add_Click({ Send-Cli "SHOWLOG"; $tabs.SelectedTab = $tabConsole })
$btnCwid.Add_Click({ Send-Cli "CWID" })
$btnDbgOn.Add_Click({ Send-Cli "DBG ON" })
$btnDbgOff.Add_Click({ Send-Cli "DBG OFF" })
$btnStatus.Add_Click({ Send-Cli "S"; $tabs.SelectedTab = $tabConsole })
$btnNet.Add_Click({ Send-Cli "NET"; $tabs.SelectedTab = $tabConsole })

function Get-SelectedBbsId {
    if ($lstBbs.SelectedItem -and ($lstBbs.SelectedItem -match '#(\d+)')) {
        return $Matches[1]
    }
    return $null
}

$btnBbsRefresh.Add_Click({ Send-Cli "BBS LIST" })
$btnBbsRead.Add_Click({ $id = Get-SelectedBbsId; if ($id) { Send-Cli "BBS READ $id" } })
$lstBbs.Add_DoubleClick({ $id = Get-SelectedBbsId; if ($id) { Send-Cli "BBS READ $id" } })
$btnBbsDel.Add_Click({
    $id = Get-SelectedBbsId
    if ($id) {
        Send-Cli "BBS DEL $id"
        Start-Sleep -Milliseconds 120
        Send-Cli "BBS LIST"
    }
})
$btnBbsClear.Add_Click({
    $res = [System.Windows.Forms.MessageBox]::Show("Delete ALL BBS messages from Flash?", "Confirm Clear", "YesNo")
    if ($res -eq "Yes") {
        Send-Cli "BBS CLEAR"
        $lstBbs.Items.Clear()
        $txtBbsBody.Text = ""
    }
})
$btnPost.Add_Click({
    $to = $txtPostTo.Text.Trim()
    $subj = $txtPostSubj.Text.Trim()
    $body = ($txtPostBody.Text -replace "`r?`n", " ").Trim()
    if (-not $to -or -not $subj -or -not $body) {
        [System.Windows.Forms.MessageBox]::Show("Please fill To, Subject, and Body.", "Missing Fields")
        return
    }
    Send-Cli "BBS POST $to $subj | $body"
    $txtPostSubj.Text = ""
    $txtPostBody.Text = ""
    Start-Sleep -Milliseconds 150
    Send-Cli "BBS LIST"
})

$btnRawSend.Add_Click({
    if ($txtRawCmd.Text.Trim()) {
        Send-Cli $txtRawCmd.Text.Trim()
        $txtRawCmd.Text = ""
    }
})
$txtRawCmd.Add_KeyDown({
    if ($_.KeyCode -eq "Enter") {
        $_.SuppressKeyPress = $true
        $btnRawSend.PerformClick()
    }
})
$btnCopyLog.Add_Click({
    if ($txtConsole.TextLength -gt 0) {
        [System.Windows.Forms.Clipboard]::SetText($txtConsole.Text)
    }
})
$btnClearLog.Add_Click({ $txtConsole.Clear() })

$form.Add_FormClosing({
    $timer.Stop()
    Stop-MuxBridge
    if ($script:port -and $script:port.IsOpen) {
        $script:port.Close()
        $script:port.Dispose()
    }
})

Refresh-Ports
[void]$form.ShowDialog()
