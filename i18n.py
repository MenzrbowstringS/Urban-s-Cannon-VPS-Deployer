"""
i18n.py — Chinese / English translation for Urban's Cannon.

Usage:
    from i18n import tr, set_lang, LANG
    label.setText(tr("host_ip"))
    set_lang("zh")  # switch to Chinese
"""

LANG = "en"  # default

_translations = {
    "en": {},
    "zh": {},
}

def add(key: str, en: str, zh: str):
    _translations["en"][key] = en
    _translations["zh"][key] = zh

def tr(key: str) -> str:
    return _translations.get(LANG, _translations["en"]).get(key, key)

def set_lang(lang: str):
    global LANG
    if lang in ("en", "zh"):
        LANG = lang

# ============================================================
# All UI strings
# ============================================================

add("app_title",       "Urban's Cannon",            "Urban's Cannon")
add("app_subtitle",    "Private VPS Deployer",       "私有 VPS 部署器")

# Segmented tabs (legacy keys, kept for compatibility)
add("tab_connection",  "Connection",    "连接")
add("tab_vpn",         "VPN Config",    "VPN 配置")
add("tab_log",         "Log",           "日志")

# Stepper step labels
add("step_connect",    "Connect",       "连接")
add("step_configure",  "Configure",     "配置")
add("step_deploy",     "Deploy",        "部署")

# Connect button states
add("connect",         "Connect",       "连接")
add("connecting",      "Connecting…",   "正在连接…")
add("connected",       "✓ Connected",   "✓ 已连接")
add("connect_failed",  "Connection failed", "连接失败")

# Connection page
add("vps_connection",  "VPS Connection",     "VPS 连接")
add("host_ip",         "Host / IP:",         "主机 / IP：")
add("ssh_port",        "SSH Port:",          "SSH 端口：")
add("username",        "Username:",          "用户名：")
add("auth_method",     "Auth Method:",       "认证方式：")
add("password",        "Password:",          "密码：")
add("ssh_key",         "SSH Key:",           "SSH 密钥：")
add("browse",          "Browse...",          "浏览...")
add("test_ssh",        "Test SSH Connection","测试 SSH 连接")
add("placeholder_host","IP address or hostname", "输入 IP 地址或域名")
add("placeholder_password", "Enter SSH password", "输入 SSH 密码")
add("placeholder_key", "~/.ssh/id_rsa",      "~/.ssh/id_rsa")
add("auth_password",   "Password",           "密码")
add("auth_key",        "SSH Private Key",    "SSH 私钥")

# VPN Config page
add("wg_settings",     "WireGuard Settings",  "WireGuard 设置")
add("listen_port",     "Listen Port:",        "监听端口：")
add("vpn_subnet",      "VPN Subnet:",         "VPN 子网：")
add("server_addr",     "Server Address:",     "服务器地址：")
add("client_addr",     "Client Address:",     "客户端地址：")
add("dns",             "DNS:",                "DNS：")
add("allowed_ips",     "Allowed IPs:",        "允许的 IP：")
add("client_section",  "Client",              "客户端")
add("client_name",     "Client Name:",        "客户端名称：")
add("output",          "Output:",             "输出路径：")
add("deploy_vpn",      "Deploy VPN",          "部署 VPN")

# Log page
add("show_finder",     "Show in Folder",      "在文件夹中显示")
add("clear_log",       "Clear Log",           "清空日志")

# Status messages
add("status_ready",    "Ready",               "就绪")
add("status_testing",  "Testing SSH connection...", "正在测试 SSH 连接...")
add("status_ssh_ok",   "SSH connection successful.", "SSH 连接成功。")
add("status_ssh_fail", "SSH connection failed.", "SSH 连接失败。")
add("status_connecting", "Connecting to VPS…",       "正在连接 VPS…")
add("status_connected",  "Connected — opening VPN config", "已连接 — 正在打开 VPN 配置")
add("status_connect_first", "Connect to your VPS first", "请先连接到你的 VPS")
# Footer connection-status indicator
add("footer_disconnected", "Not connected",          "未连接")
add("footer_connecting",   "Connecting…",            "正在连接…")
add("footer_connected",    "Connected",              "已连接")
add("status_validation_failed", "Validation failed", "输入校验失败")
add("status_deploying", "Deploying WireGuard VPN...", "正在部署 WireGuard VPN...")
add("status_deploy_ok", "Deployment complete.", "部署完成。")
add("status_deploy_fail", "Deployment failed. See log for details.", "部署失败，详见日志。")

# Dialog titles
add("dlg_select_key",  "Select SSH Private Key", "选择 SSH 私钥")
add("dlg_save_config", "Save Config As",         "保存配置文件为")
add("dlg_all_files",   "All Files (*)",          "所有文件 (*)")
add("dlg_wg_conf",     "WireGuard Config (*.conf);;All Files (*)", "WireGuard 配置 (*.conf);;所有文件 (*)")

# Log messages
add("log_ssh_test",    "--- Test SSH Connection ---", "--- 测试 SSH 连接 ---")
add("log_deploy_start","Starting WireGuard VPN Deployment", "开始部署 WireGuard VPN")
add("log_separator",   "=" * 50,                      "=" * 50)
add("log_error_prefix","Error: ",                     "错误：")
add("log_troubleshooting",
    "Troubleshooting:\n"
    "  1. Verify VPS runs Ubuntu 22.04+ or Debian 11+.\n"
    "  2. Confirm root/sudo access.\n"
    "  3. Check no other WireGuard instance is running.\n"
    "  4. Ensure UDP port is open in VPS firewall/security group.",
    "故障排查：\n"
    "  1. 确认 VPS 运行 Ubuntu 22.04+ 或 Debian 11+。\n"
    "  2. 确认有 root/sudo 权限。\n"
    "  3. 检查没有其他 WireGuard 实例在运行。\n"
    "  4. 确保 VPS 防火墙/安全组已开放 UDP 端口。")
add("log_file_missing", "Config file no longer exists.", "配置文件已不存在。")

# Language switch
add("lang_label",      "EN",          "中")

# ============================================================
# Help / Instructions dialog
# ============================================================
add("help_title",     "How to Use",                   "使用说明")
add("help_tooltip",   "How to use",                   "使用说明")
add("help_got_it",    "Got it",                       "知道了")
add("help_dont_show", "Don't show this on startup",   "启动时不再自动显示")

_HELP_EN = """
<div style="color:#E8E2D6; font-size:13px;">
<p style="color:#A89C8B;">This tool automatically deploys your Ubuntu / Debian VPS as a private VPN
server and, by default, generates a WireGuard-importable
<span style="color:#C5854C;"><b>.conf</b></span> file on your Desktop.</p>

<p style="color:#F2ECE0;"><b>Before you start, prepare</b></p>
<ul style="color:#A89C8B;">
<li>The VPS Public IPv4</li>
<li>SSH username (usually <b>root</b>)</li>
<li>SSH port (usually <b>22</b>)</li>
<li>SSH password or SSH private key</li>
<li>Ubuntu or Debian with Python 3.9+</li>
</ul>

<p style="color:#F2ECE0;"><b>Steps</b></p>
<ol style="color:#A89C8B;">
<li>Enter the VPS IP, SSH port, username, and auth method.</li>
<li>Click <span style="color:#C5854C;"><b>Connect</b></span> to test and connect to the VPS.</li>
<li>Use Devices to see reserved addresses. Enter a unique device name and keep Auto enabled.</li>
<li>Choose Add device on an existing server or Deploy VPN on a new server. Settings includes DNS and optional MTU.</li>
<li>When finished, the app generates the WireGuard
    <span style="color:#C5854C;"><b>.conf</b></span> file in a server-specific folder under Desktop/Urban-Cannon.</li>
<li>Open WireGuard and import the .conf file to enable the connection.</li>
</ol>

<p style="color:#F2ECE0;"><b>Note</b></p>
<p style="color:#A89C8B;">Do not share the generated .conf file &mdash; it contains your VPN
private key. If the VPN can't connect, check whether your VPS provider's
firewall has opened <span style="color:#57B89A;"><b>UDP port 51820</b></span>.</p>

<p style="color:#C5854C;"><i>Everyone deserves the right to choose &mdash; MenZenithRBowstringS</i></p>
</div>
"""

_HELP_ZH = """
<div style="color:#E8E2D6; font-size:13px;">
<p style="color:#A89C8B;">本工具用于将你的 Ubuntu / Debian VPS 自动部署为私人 VPN 服务器，并默认在
桌面生成可导入 WireGuard 的 <span style="color:#C5854C;"><b>.conf</b></span> 配置文件。</p>

<p style="color:#F2ECE0;"><b>使用前请准备</b></p>
<ul style="color:#A89C8B;">
<li>VPS 的 Public IPv4</li>
<li>SSH 用户名（通常为 <b>root</b>）</li>
<li>SSH 端口（通常为 <b>22</b>）</li>
<li>SSH 密码 或 SSH Private Key</li>
<li>安装了 Python 3.9+ 的 Ubuntu 或 Debian 服务器</li>
</ul>

<p style="color:#F2ECE0;"><b>使用步骤</b></p>
<ol style="color:#A89C8B;">
<li>输入 VPS IP、SSH 端口、用户名和登录方式。</li>
<li>点击 <span style="color:#C5854C;"><b>Connect</b></span> 测试并连接 VPS。</li>
<li>在设备列表查看已用地址，填写新设备名称，保持自动分配勾选。</li>
<li>已有服务器点击「添加设备」，新服务器点击「部署 VPN」。网络设置中可调整 DNS 和 MTU。</li>
<li>部署完成后，在桌面 Urban-Cannon 下对应的服务器目录查找 WireGuard
    <span style="color:#C5854C;"><b>.conf</b></span> 文件。</li>
<li>打开 WireGuard，导入该 .conf 文件即可启用连接。</li>
</ol>

<p style="color:#F2ECE0;"><b>注意</b></p>
<p style="color:#A89C8B;">请不要分享生成的 .conf 文件，它包含你的 VPN 私钥。若 VPN 无法连接，
请检查 VPS 服务商防火墙是否已开放 <span style="color:#57B89A;"><b>UDP 51820</b></span> 端口。</p>

<p style="color:#C5854C;"><i>每个人都该有选择的权利 —— MenZenithRBowstringS</i></p>
</div>
"""

add("help_html", _HELP_EN, _HELP_ZH)

# Device inventory and diagnostics
add("devices", "Devices", "设备列表")
add("refresh", "Refresh", "刷新")
add("speed", "Speed test", "测速")
add("automatic", "Auto", "自动分配")
add("default_mtu", "Client default", "客户端默认值")
add("name_hint", "e.g. Office phone", "例如 我的手机")
add("details", "Settings", "网络设置")
add("search", "Filter by device or IP", "搜索设备名称或 IP")
add("device", "Device", "设备")
add("address", "Reserved IPs", "已分配地址")
add("seen", "Last handshake", "最近握手")
add("traffic", "Received / sent", "收取 / 发送")
add("state", "Source", "记录来源")
add("both", "Saved + live", "已保存并加载")
add("live", "Live only", "仅运行中")
add("saved", "Saved only", "仅配置文件")
add("unnamed", "Unnamed", "未命名")
add("never", "No record", "暂无记录")
add("inventory_hint", "Local time · Traffic from the server’s perspective since interface start.",
    "时间按本地时区显示，流量从服务器角度统计，接口重启后重新计数。")
add("forward_off", "IPv4 forwarding is off. Deployment will enable it.", "IPv4 转发已关闭，部署时将开启。")
add("first", "New WireGuard server", "新 WireGuard 服务器")
add("new_device", "Add device", "添加设备")
add("speed_prompt", "Download 5 MB each on this computer and VPS from Cloudflare? Both exit IPs and measurements will be stored locally.",
    "从 Cloudflare 向本机和 VPS 各下载 5 MB 测速文件？两个出口 IP 和测速结果将保存在本机。")
add("speed_running", "Testing both connections…", "正在测试本机与 VPS…")
add("local_speed", "This computer · current route", "本机 · 当前线路")
add("remote_speed", "VPS outbound", "VPS 出口")
add("compare", "Repeat with VPN on and off. A short download includes connection setup and cannot prove throttling.",
    "可分别在连接和断开 VPN 后测试。短测包含建连时间，单次结果无法证明限速。")
add("slow_path", "The VPS sample was faster. Compare local Wi-Fi, route latency and packet loss.",
    "本次 VPS 出口更快。建议对比本地 Wi-Fi、跨区延迟和丢包情况。")
add("slow_vps", "The VPS sample was slower. Repeat at another time and check server traffic and plan limits.",
    "本次 VPS 出口较慢。可换时段复测，检查服务器流量占用与套餐带宽。")
add("failed_sample", "Sample failed", "本次测速失败")
add("previous", "Previous sample", "上次测速")
add("full", "No free address in this subnet.", "这个子网没有可用地址。")
add("duplicate", "This name is already in use.", "已有同名设备，请换一个名称。")
add("invalid_ip", "Choose an unused /32 address in this subnet.", "请填写子网内未被占用的 /32 地址。")
add("path_hint", "Existing file protected. A numbered copy will be created.", "已有同名文件，将自动添加编号，保留原文件。")
add("wait", "Wait for the current operation to finish.", "请等待当前操作完成。")
add("error", "Could not complete operation", "操作未完成")
add("mtu_tip", "Use the default first. If large transfers stall, compare 1380 or 1280 on a new profile.",
    "建议先用默认值。若大文件传输卡住，可在新配置中试用 1380 或 1280 对比。")
add("connect_note", "Connected", "已连接")
add("history", "VPS history", "服务器记录")
add("this_device", "Local speed", "本机测速")
add("local_prompt", "Download 5 MB from Cloudflare and record this connection’s exit IP locally?",
    "从 Cloudflare 下载 5 MB 测速文件，并在本机记录当前出口 IP？")
add("history_title", "Devices and speed by server", "按服务器查看设备和网速")
add("snap_time", "Last snapshot", "最近快照")
add("snap_note", "Local snapshots only. Connect and refresh to update devices. Passwords and keys are excluded.",
    "这里只显示本机快照。连接相应服务器并刷新可更新设备记录。快照不含密码或密钥。")
add("speed_history", "Speed history", "测速记录")
add("route", "Exit IP", "出口 IP")
add("vps_exit", "VPS exit IP", "VPS 出口 IP")
add("time", "Time", "时间")
add("first_ms", "First byte", "首字节耗时")
add("client_mbps", "Local Mbps", "本机 Mbps")
add("vps_mbps", "VPS Mbps", "VPS Mbps")
add("same_exit", "The two samples used the same exit IP.", "本机与 VPS 的测速出口 IP 一致。")
add("diff_exit", "Different exit IPs. The local sample may be using another route.",
    "两个测速出口 IP 不同，本机流量可能走了其他线路。")
add("forget", "Forget locally", "移除本机记录")
add("forget_q", "Remove this local snapshot and its speed history? Server devices and .conf files will stay unchanged.",
    "移除这条本机快照及对应的测速记录？服务器上的设备和配置文件均会保留。")
add("no_samples", "No speed samples yet", "暂无测速记录")
add("empty_devices", "No saved devices for this server", "这台服务器还没有设备记录")
add("storage_error", "Local history unavailable", "本机记录暂不可用")
add("speed_detail", "First byte includes connection and TLS setup. Speeds are short HTTPS downloads.",
    "首字节耗时包含连接和 TLS 握手时间。此处显示短时 HTTPS 下载速度。")
add("speed_done", "Speed test completed", "测速完成")
add("running_local", "Testing the current route…", "正在测试本机当前线路…")
add("connected_to", "Server", "当前服务器")
add("memory_only", "History will only be available this session.", "本次只能在应用运行期间查看记录。")
add("choose_site", "Select VPS", "切换服务器")
add("history_hint", "Connect to a VPS to save its first snapshot.", "首次连接 VPS 后，这里会显示设备快照。")

# Desktop workspace
add("ssh_ready", "Verified", "已验证")
add("nav_connect", "Connection", "服务器连接")
add("nav_device", "Add device", "添加设备")
add("nav_log", "Deployment", "部署日志")
add("nav_history", "My servers", "我的服务器")
add("nav_speed", "Speed test", "网络测速")
add("intro_connect", "Sign in over SSH to read your WireGuard settings and devices.", "读取 WireGuard 配置与设备列表，不会修改服务器。")
add("intro_device", "Create a client profile for one device at a time.", "每台设备使用独立的地址与配置文件。")
add("intro_log", "Check the current task and locate the generated profile.", "查看操作结果，找到生成的 WireGuard 配置文件。")
add("intro_history", "Compare snapshots and speed samples saved on this computer.", "按服务器查看本机保存的设备快照及测速记录。")
add("intro_speed", "Compare download speed on the current route and from your VPS.", "测试当前线路，或对比本机与 VPS 的下载速度。")
add("access", "SSH credentials", "SSH 登录信息")
add("host", "Server IP or hostname", "服务器 IP 或域名")
add("ssh_port_short", "SSH port", "SSH 端口")
add("login_user", "Username", "用户名")
add("method", "Authentication", "登录方式")
add("password_short", "Password", "密码")
add("privacy", "Only standard username presets are remembered.", "仅记住常用用户名，不保存密码或私钥。")
add("connect_action", "Connect to server", "连接服务器")
add("working", "Working…", "正在处理…")
add("open_settings", "Network settings", "网络设置")
add("device_name", "Device name", "设备名称")
add("assigned", "Client address", "客户端地址")
add("storage", "Save profile to", "配置文件位置")
add("new_profile", "Client profile", "客户端配置")
add("locked_tip", "Connect to a server to add a device.", "连接服务器后即可添加设备。")
add("scope", "Saved server", "服务器快照")
add("test_mode", "Test mode", "测试模式")
add("quick", "Quick · 5 MB per endpoint", "快速测速 · 每端 5 MB")
add("detailed", "Detailed · 10 MB per endpoint", "详细测速 · 每端 10 MB")
add("route_test", "Test this computer", "测试本机")
add("pair_test", "Test both", "双端对比")
add("speed_tip", "Cloudflare receives the test requests. Exit IPs and results are stored locally. A detailed test compares one connection with four concurrent connections.", "通过 Cloudflare 测速，出口 IP 和结果保存在本机。详细测速会对比单连接和四连接下载。")
add("empty_speed", "Run a test to see the exit IP, throughput and time to first byte.", "开始测速后，这里会显示出口 IP、下载速度和首字节耗时。")
add("single", "Single", "单连接")
add("parallel", "4 streams", "四连接")
add("transfer", "After first byte", "首字节后")
add("scope_local", "Current route", "本机当前线路")
add("scope_vps", "VPS", "服务器出口")
add("choose_copy", "Save MTU test copy", "生成 MTU 测试副本")
add("mtu_note", "If large transfers stall, create a copy for this device. Activate only one profile at a time. The original and server stay unchanged.", "如果大文件传输卡住，可为同一设备生成测试副本。副本含原密钥，只能轮流启用，不会修改原文件或服务器。")
add("copy_saved", "Test profile saved", "已保存测试副本")
add("keep_original", "Original profile", "原配置文件")
add("choose_profile", "Choose a client profile", "选择客户端配置")
add("compare_mode", "Download comparison", "下载对比")
add("recent_first", "Newest first", "最新记录在前")
add("active_site", "Selected server", "当前服务器")
add("refresh_site", "Refresh devices", "刷新设备")
add("read_only", "Existing server settings are read-only.", "已部署服务器的端口和地址为只读。")
add("network_edit", "Check the address and subnet before first deployment.", "首次部署前请确认服务器地址和子网。")
add("log_empty", "Deployment details will appear here.", "开始连接或部署后，操作记录将显示在这里。")
add("apply", "Apply", "应用")
add("cancel", "Cancel", "取消")
add("guide", "Help", "使用帮助")
add("clear_snapshot", "Remove record", "移除记录")
add("new_server", "No devices yet", "尚无已部署设备")
add("relative", "Bars compare results within this test. Time and speed use separate scales.", "条形长度仅比较本次结果，速度与耗时分别按各自最大值显示。")
add("test_unit", "Download in Mbps · first byte in ms", "下载速度单位为 Mbps，首字节耗时单位为毫秒")
add("parallel_hint", "Four streams were faster. Single downloads may be more sensitive to latency. This does not establish a bandwidth limit.", "四连接更快，单个下载可能更受延迟影响。仅凭这一结果无法判断是否限速。")
add("compare_hint", "Compare a second run with background uploads paused and the VPN off. Keep the same test mode.", "建议暂停后台上传，在相同模式下分别测试开启和关闭 VPN 的速度。")
add("route_test_label", "Source", "来源")
add("locked_tip_speed", "Connect to a VPS to compare both endpoints.", "连接 VPS 后可使用双端对比。")
add("guide_connect", "1. Enter the SSH host, port, user and password or private key. The server needs Python 3.9+ and root or passwordless sudo on Ubuntu or Debian.", "1. 填写服务器地址、SSH 端口、用户名和密码或私钥。Ubuntu 或 Debian 服务器需要 Python 3.9+、root 或免密 sudo。")
add("guide_add", "2. Give the device a unique name. Auto reserves a free address. Check the UDP port in your cloud firewall, then import the saved .conf in WireGuard.", "2. 输入唯一的设备名，保持自动分配。检查云防火墙的 UDP 端口，然后在 WireGuard 中导入生成的 .conf 文件。")
add("guide_snap", "3. My servers lists snapshots by host and SSH port. To update a snapshot, connect and choose Refresh on Add device.", "3. 我的服务器按主机地址和 SSH 端口保存快照。连接后在添加设备页点击刷新即可更新快照。")
add("guide_key", "Keep profiles private. Profiles contain keys. Removing a history entry does not remove any server peer.", "配置文件包含密钥，请勿分享。移除本机记录不会删除服务器上的设备。")
add("recent", "Recent servers", "最近连接")
add("reuse", "Fill address", "填入地址")
add("recent_hint", "Select a saved address. You’ll need to sign in again.", "选取已保存的地址，登录时仍需验证身份。")
add("speed_first", "First byte (ms)", "首字节 (ms)")

add("sr_open", "Import into Shadowrocket", "导入 Shadowrocket")
add("sr_file", "Choose an existing .conf", "选择已有 .conf 文件")
add("sr_help", "Transfer a client profile without redeploying.", "无需重新部署，使用已有客户端配置即可导入。")
add("transfer_warning", "Contains the device private key. Stop screen sharing and use only on the intended device.", "配置含设备私钥，请先停止屏幕共享，只在目标设备上使用。")
add("show_qr", "Reveal WireGuard QR for 60 seconds", "显示 WireGuard 二维码 60 秒")
add("qr_large", "This profile is too large for a QR code. Use Copy.", "配置过长，请改用复制。")
add("copy_profile", "Copy for Shadowrocket", "复制到 Shadowrocket")
add("copy_confirm", "The clipboard will contain a private key. Other apps, clipboard history or synced devices may retain it. Clear unchanged text after 60 seconds. Continue?", "剪贴板会包含私钥，其他应用、剪贴板历史或同步设备可能保留副本。60 秒后若内容未变会清空。继续复制吗？")
add("sr_steps", "Copy, then open Shadowrocket and confirm Add. If no prompt appears, use Paste on Home. Use a separate profile per device.", "复制后打开 Shadowrocket，确认添加节点。没有弹窗时，在首页点「粘贴」。每台设备请使用独立配置。")
add("scan_seconds", "Closes in {} s. If scanning is unsupported, use Copy.", "{} 秒后关闭。不识别二维码时请使用复制导入。")
add("sr_invalid", "Select a single-peer WireGuard client .conf generated by this app. Server profiles, scripts and unsupported fields are rejected.", "请选择本软件生成的单设备客户端 .conf 文件。不能使用服务器配置、脚本或不支持的字段。")
add("auth_failed", "SSH authentication failed. Verify the username, password or key in the cloud console. Tencent Ubuntu usually uses ubuntu. AWS Debian uses admin.", "SSH 认证失败。请核对云控制台的用户名、密码或密钥。腾讯云 Ubuntu 通常用 ubuntu，AWS Debian 通常用 admin。")
add("sudo_missing", "SSH reached the server. Use root or an account with passwordless sudo for Python 3.", "已登录服务器，但当前账户无法免密执行 sudo python3。请使用具有对应权限的账户。")
add("python_missing", "Install Python 3.9+ on the server before deployment.", "服务器需要先安装 Python 3.9 或更高版本。")
add("account_tip", "Editable. Tencent Ubuntu often uses ubuntu, Debian on EC2 uses admin. Use the account shown in your cloud console.", "可选或直接输入用户名。腾讯云 Ubuntu 常用 ubuntu，EC2 Debian 常用 admin，以云控制台为准。")
add("health_title", "Deployment checks", "部署检查")
add("fix_forward", "Repair forwarding", "修复转发")
add("fix_confirm", "Enable system-wide IPv4 forwarding and persist it in /etc/sysctl.d/99-zz-urbans-cannon.conf. Back up /etc/sysctl.conf before changing explicit IPv4 forwarding zeros there. Does not change cloud firewall rules. Continue?", "将开启系统级 IPv4 转发并写入 /etc/sysctl.d/99-zz-urbans-cannon.conf。如果 /etc/sysctl.conf 明确关闭了转发，将先备份再修正对应项。不会修改云防火墙。继续吗？")
add("persist", "Keep IPv4 forwarding enabled after reboot", "重启后保持 IPv4 转发开启")
add("fix_ok", "Forwarding verified. Check the cloud UDP rule and client handshake separately.", "已复查 IPv4 转发。请另行确认云端 UDP 规则和客户端握手。")
add("network_status", "{0}   ·   Egress {1}   ·   IPv4 forwarding {2}", "{0}   ·   出口 {1}   ·   IPv4 转发{2}")
add("on_state", "on", "已开启")
add("off_state", "off", "已关闭")
add("rules_note", "Standard NAT or FORWARD rules not confirmed. Check custom firewall policies.", "未确认标准 NAT 或 FORWARD 规则，请检查自定义防火墙策略。")
add("start_note", "wg0 startup at boot is not confirmed.", "未确认 wg0 开机自启。")
add("conflict_note", "Found settings that disable forwarding. Check precedence", "发现关闭转发的设置，请核对优先级")
add("port_note", "Allow UDP {0} in the cloud firewall. After importing, refresh My servers to check the handshake.", "云防火墙需放行 UDP {0}。导入后在「添加设备」刷新，再查看设备最近握手。")
add("verified_peer", "Server verified the active peer and IPv4 forwarding. Client handshake pending.", "服务端已核对设备地址与 IPv4 转发，客户端握手待验证。")
add("os_hint", "Check your image. Ubuntu or Debian with systemd and Python 3.9+ is required.", "请检查系统镜像。仅支持带 systemd 和 Python 3.9+ 的 Ubuntu 或 Debian，更换 SSH 用户名无法改变镜像。")
