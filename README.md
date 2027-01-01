# Urban's Cannon — VPS 自动部署

## 下载 Download

| 平台 Platform | 下载 Download | 版本 Version |
|:---:|---|---|
| Windows | [Urbans-Cannon-1.7-Windows-Setup.exe](https://github.com/MenzrbowstringS/Urban-s-Cannon-VPS-Deployer/releases/download/v1.7-win/Urbans-Cannon-1.7-Windows-Setup.exe) | v1.7 |
| macOS | [Urbans-Cannon-1.7.dmg](https://github.com/MenzrbowstringS/Urban-s-Cannon-VPS-Deployer/releases/download/v1.7-mac/Urbans-Cannon-1.7.dmg) | v1.7 |

---

## 更新日志 Changelog

| 版本 | 日期 | 更新内容 |
|---|---|---|
| v1.7 | 2027-01-01 | Shadowrocket 导入、启动画面、常用 SSH 用户名、部署前后检查与独立转发修复。 |
| v1.6 | 2027-01-01 | 深钛灰与暖铜色界面，分段切换密码与 SSH 私钥，设备地址高亮，双端测速新增对比条。 |
| v1.5 | 2027-01-01 | 重设计五个工作页面，按钮随文字和窗口调整。增加单连接与四连接对比、首字节后传输速度和本机 MTU 测试副本。 |
| v1.4 | 2027-01-01 | 按服务器分组的设备快照和配置目录，独立本机测速，双端出口 IP、首字节时间、下载速度与历史对比。 |
| v1.3 | 2027-01-01 | 设备列表与最近握手，自动查找空闲 IP，重名与路由冲突检查，转发检测，可选测速及 MTU。 |
| v1.2 | 2026-06-05 | 新增多设备支持：再次部署时自动复用服务器密钥、自动递增客户端 IP、使用 `wg set` 热添加 Peer 不中断已有连接。修复 Windows 桌面图标模糊（缺少中间尺寸）。修复 macOS 构建脚本覆盖自定义图标的问题。 |
| v1.1 | 2026-06-05 | 统一版本号，macOS 支持多设备部署。 |
| v1.0 | 2026-06-05 | 首个发布版本，支持 macOS 和 Windows。 |

| Version | Date | Changes |
|---|---|---|
| v1.7 | 2027-01-01 | Shadowrocket transfer, startup view, SSH username presets, deployment checks and independent forwarding repair. |
| v1.6 | 2027-01-01 | Titanium and copper workspace, segmented SSH authentication, highlighted peer addresses and side-by-side speed metrics with comparison bars. |
| v1.5 | 2027-01-01 | Responsive bilingual desktop workspace, one vs. four connections, transfer rate after first byte, and optional MTU test copies. |
| v1.4 | 2027-01-01 | Per-server inventory and output folders, local-only speed tests, exit IPs, time to first byte and measurement history. |
| v1.3 | 2027-01-01 | Search devices, find unused addresses, check conflicts and forwarding, compare speeds and select an optional MTU. |
| v1.2 | 2026-06-05 | Multi-device support: reuses server keys on subsequent deploys, auto-increments client IP, hot-adds peers via `wg set` without disrupting existing connections. Fixed blurry Windows desktop icon. Fixed macOS build script overwriting custom icon. |
| v1.1 | 2026-06-05 | Unified version numbers, macOS multi-device support. |
| v1.0 | 2026-06-05 | Initial release, supports macOS and Windows. |

---

## 中文

一款 macOS / Windows 桌面应用，帮你自动在 Ubuntu 或 Debian VPS 上部署私人VPN 服务器——无需任何命令行知识。

### 区分服务器和线路

在侧栏点「我的服务器」，从顶部菜单切换服务器。首次连接时开始记录，按主机地址和 SSH 端口区分。使用域名时按输入的域名归档。如果同一地址更换了主机，可先移除原来的本机记录。每个地址保留最新设备快照及最近 30 次测速，存放于本机应用数据目录，不含 SSH 密码或密钥。移除记录不会撤销设备，也不会删除配置文件。

「网络测速」中的「测试本机」无需登录。连接后「双端对比」分别显示本机与 VPS 的 Cloudflare 出口 IP、下载 Mbps、首字节耗时。先后在 VPN 开关两种状态下测试可比较线路。出口地址由单独的 HTTPS 请求测得，分流规则可能影响结果。

### Shadowrocket 与连接检查

- 在「服务器连接」页选择「导入 Shadowrocket」打开已有客户端文件。新设备部署成功后也可以从日志页直接导入。参考 [Shadowrocket 社区手册](https://github.com/LOWERTOP/Shadowrocket/wiki) 的 WireGuard 添加方式，复制后打开 Shadowrocket 确认添加，或在其首页点击粘贴。手机可尝试扫描临时 WireGuard 二维码，支持情况取决于客户端版本。使用独立的设备配置，不要把同一份配置用于多台设备。
- 本软件不上传配置。二维码或剪贴板包含私钥。避免屏幕共享、剪贴板同步和历史记录。二维码约 60 秒后关闭，剪贴板文本未变时会在约 60 秒后或正常退出时尝试清除。系统和第三方副本无法撤回。
- 服务器需为 Ubuntu 或 Debian，使用 systemd、Python 3.9+、iproute2 和 root 或免密 sudo。首次部署使用 apt。用户名可以自填或选择。参考[腾讯云账户文档](https://cloud.tencent.com/document/product/1207/44578)和 [AWS 镜像账户文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/TroubleshootingInstancesConnecting.html)。仅记录成功使用的 root、ubuntu、debian、admin 预设，按主机和 SSH 端口区分。不会自动重试其他账户。
- 连接和刷新时只读检查出口网卡、转发、标准 NAT/FORWARD 规则及开机自启。自定义防火墙未命中标准规则时请人工确认。部署后核对新设备公钥、地址和转发状态。云端 UDP 放行、真实客户端握手和上网需要另外确认。
- 确认持久化后会启用系统级 IPv4 转发，创建 /etc/sysctl.d/99-zz-urbans-cannon.conf，并在备份 /etc/sysctl.conf 后将其中明确关闭 ip_forward 或 conf.all.forwarding 的行修正为 1。不会重载所有 sysctl。请先核对主机路由和防火墙策略。其他启动脚本或优先级更高的配置可能覆盖设置。持久化修复独立于添加设备，后者失败时已生效的修复仍保留。

### 添加手机或其他设备

1. 连接后打开「设备列表」，可按名称或 IP 搜索，查看最近一次握手和累计流量。「刷新」会重新读取服务器。旧配置没有名称注释时显示「未命名」。最近握手不代表持续在线。
2. 输入唯一名称，例如 `iphone`。保持「自动分配」开启即可。软件合并 wg0 运行状态和配置文件中的地址，跳过服务器、离线设备和已分配路由。手动指定时须填写空闲的 `/32` 地址。
3. 点击「添加设备」。提交时会加锁并重新检查。已有设备无需重新导入。原文件会保留，同名新文件自动加编号。添加失败时先刷新再重试。
4. 遇到断流时先看 IPv4 转发提示。部署会按需开启当前转发，可勾选持久化。旧服务器可以单独点击「修复转发」。新服务器在 wg0 启动时开启转发。
5. 「网络测速」经确认后从 Cloudflare 下载，快速测速每端 5 MB，详细测速每端 10 MB。本机使用当前网络，可对照 VPN 开关前后的结果。短测包含建连时间，结果受线路、时段及缓存影响。若只有大包传输停滞，可在「网络设置」尝试 1380 或 1280 的 MTU，默认由客户端决定，仅影响新文件。

### 判断慢在哪里

- 在相同网络环境下暂停后台上传，用同一模式分别测 VPN 关闭与开启时的表现。只有你主动运行测速，应用才会请求 Cloudflare。双端测试按顺序运行，本机走当前系统路线，SSH 登录本身不会打开隧道。
- 详细模式分别下载 1 × 5 MB 和同时下载 4 × 1.25 MB。四连接使用总字节数除以实际总耗时。首字节后速度剔除了 DNS、建连和响应等待。测试只能反映当次 HTTPS 下载表现，无法证明服务商设置了带宽上限。
- 若握手正常但大文件卡住，在网络测速页选择 1380 或 1280 并点「生成 MTU 测试副本」，选择单设备的客户端配置。应用会在原目录另存副本。导入后只启用其中一个配置，测试完可切回原件。副本含同一私钥，不能用于另一台设备。
- 升级保留 v1.4 设备与测速历史。旧测速没有记录的项目以短横线显示。

### 本软件的功能

- 通过 SSH 连接你的 VPS（支持密码或私钥）
- 在 VPS 上安装并配置 WireGuard VPN 服务器
- 启用 IPv4 转发并配置 NAT 伪装
- 按服务器在桌面 Urban-Cannon 文件夹生成 WireGuard 客户端 `.conf` 文件
- `.conf` 文件可直接导入官方 WireGuard 应用

### 本软件不做的事

- **不会**自己连接 VPN
- **不会**使用系统 VPN 扩展
- **不包含**内置 VPN 客户端
- **不会**将你的 VPS 凭据、SSH 密钥或 WireGuard 密钥发送给任何第三方
- **不会**修改 VPS 上的 SSH 设置、云安全组或 SSH 端口
- **不会**禁用 root 登录或以任何方式更改 SSH 访问权限

### 使用要求

**你的电脑：**

- macOS（预编译版为 Apple Silicon）或 Windows 10+
- Python 3.11+（从源码运行时需要）
- [WireGuard 客户端](https://www.wireguard.com/install/)（用于导入和使用生成的配置）

**你的 VPS：**

- Ubuntu 22.04、Ubuntu 24.04 或 Debian 11+
- Python 3.9+，使用标准 wg0.conf 和单个服务器 IPv4 子网
- Root SSH 权限（或具有免密 `sudo` 的用户）
- VPS 防火墙/安全组中开放 UDP **51820** 端口（或自定义端口）

### 从源码运行

**macOS：**

```bash
cd Urban-s-Cannon-VPS-Deployer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

**Windows：**

```bat
cd Urban-s-Cannon-VPS-Deployer
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### 打包 macOS 版本

```bash
cd Urban-s-Cannon-VPS-Deployer
chmod +x build_macos.sh
./build_macos.sh
```

`.app` 文件在 `dist/Urban's Cannon.app`

制作 DMG 安装包：

```bash
chmod +x create_dmg.sh
./create_dmg.sh
```

`.dmg` 文件在 `dist/Urbans-Cannon-1.7.dmg`

### 打包 Windows 版本

**准备条件：** Python 3.11+、[Inno Setup 6+](https://jrsoftware.org/isinfo.php)

**本地构建：**

```bat
cd Urban-s-Cannon-VPS-Deployer
build_windows.bat
```

构建产物在 `dist\Urban's Cannon\Urban's Cannon.exe`。

**制作安装包：**

```bat
iscc installer.iss
```

安装包在 `dist\Urbans-Cannon-1.7-Windows-Setup.exe`。

**GitHub Actions（推荐）：** 推送匹配 `v*-win` 的 tag（如 `v1.0-win`），GitHub Actions 会自动构建并将安装包发布为 Release。

### 使用步骤

1. **打开应用** — 双击 `Urban's Cannon` 或运行 `python main.py`。
2. **填写 VPS 信息：** 主机 IP（如 `1.2.3.4`）、SSH 端口（通常是 `22`）、SSH 用户名（以云镜像为准）、认证方式（密码或 SSH 私钥）。
3. **点击「连接」** — 先测试 SSH 连接，不会修改任何东西。
4. **填写设备名称**，默认自动选择空闲地址。
5. **点击「部署 VPN」或「添加设备」** — 自动连接 VPS、安装 WireGuard、配置服务器、在桌面生成客户端配置。
6. **找到配置文件** — 默认保存在桌面 `Urban-Cannon/<服务器>_<SSH端口>/`，文件名为 `<客户端名称>-wireguard.conf`。
7. **导入 WireGuard** — 打开 WireGuard 应用 → 点击「从文件导入隧道…」→ 选择 `.conf` 文件 → 点击「激活」。
8. **验证** 连接后打开网页并查看设备最近握手。

### 故障排查

**SSH 连接失败：** 确认 VPS IP 正确、SSH 端口未被屏蔽、检查用户名和密码/SSH 密钥、尝试手动连接 `ssh root@your-vps-ip`。

**部署失败：** 查看应用日志、确认 VPS 运行 Ubuntu 22.04+ 或 Debian 11+、确认有 root 或 sudo 权限、在 VPS 上手动运行 `apt update`。

**WireGuard 服务无法启动：**

```bash
systemctl status wg-quick@wg0 --no-pager
wg show
ip route
```

常见修复：

```bash
systemctl restart wg-quick@wg0   # 重启服务
modprobe wireguard               # 检查内核模块
journalctl -u wg-quick@wg0 -n 50 --no-pager   # 查看日志
```

**VPN 已连接但无法上网：** 确认 IPv4 转发已启用（`sysctl net.ipv4.ip_forward` 应为 `1`）、确认 iptables 规则已生效。**最重要：检查 VPS 服务商的防火墙/安全组**，很多服务商（AWS、DigitalOcean、Vultr、阿里云、腾讯云等）默认屏蔽 UDP 端口，需手动开放 UDP 51820。

### 安全提醒

- **生成的 `.conf` 文件包含你的私钥，请勿分享给任何人。**
- 部署通过 SSH 运行，客户端私钥在本机生成。首次部署会安装软件包并添加 iptables 转发和 NAT 规则。
- SSH 密码不会保存到磁盘。
- WireGuard 私钥不会显示在界面日志中。
- 请仅在你自己的 VPS 上使用本软件。
- 永远不要分享你的 VPS root 密码。

### 许可

本项目按原样提供，仅供个人使用。使用风险自负。

---

## English

A macOS / Windows desktop application that helps you automatically configure a personal VPN server on your Ubuntu or Debian VPS — no command-line knowledge required.

### Compare servers and routes

Open **My servers** to switch hosts. Local storage keeps the latest snapshot and 30 measurements per entered host and SSH port, excluding keys and passwords. Hostnames are indexed by name. Forget an old snapshot when reusing an address for a replacement server. Forgetting a record leaves VPN devices and files intact.

**Test this computer** works before login. After login, **Test both** compares both systems and records exit IP, Mbps and time to first byte. Exit IP is sampled through a separate Cloudflare request and may depend on routing rules.

### Add another device

Connect, open **Devices** and search by name or IP. **Refresh** reloads the snapshot. The last handshake is a timestamp, not continuous presence. Legacy peers without a name comment appear as unnamed. Enter a unique name, keep **Auto** enabled and click **Add device**. Offline peers and routed IPv4 ranges stay reserved. The server rechecks under a lock. Existing config files are preserved. Refresh after interrupted deployments.

Adding a device checks IPv4 forwarding and restores it at runtime when disabled. New servers also enable it when wg0 starts. Select persistent forwarding during deployment or use Repair forwarding on an existing installation. **Speed test** requests confirmation before downloading 5 MB per endpoint in quick mode or 10 MB in detailed mode from Cloudflare. Compare the current route with and without a VPN. Short samples include setup time. For stalled large transfers, **Settings** offers optional MTUs of 1380 or 1280 on new profiles.

### Shadowrocket and diagnostics

Choose **Import into Shadowrocket** on Connection or after a successful deployment. Copy a single client profile and confirm Add in Shadowrocket. If necessary, use Paste on its home page. WireGuard QR support depends on the client. The QR contains a private key and closes after about a minute. Unchanged clipboard text is cleared after about a minute or on normal exit. Copies in history or on other devices cannot be recalled.

Ubuntu and Debian require systemd, Python 3.9+, iproute2 and root or passwordless sudo. Choose the cloud image username or type your own. Only successful standard presets are remembered for that host and port. Inspection checks egress, forwarding, standard NAT and FORWARD rules, and service startup. Check the cloud UDP rule and actual client handshake separately.

After confirmation, persistent repair enables system-wide IPv4 forwarding, creates /etc/sysctl.d/99-zz-urbans-cannon.conf and backs up /etc/sysctl.conf before changing explicit ip_forward or conf.all.forwarding zeros there. Check the routing policy first. Other startup scripts can override these settings. This change is independent of adding peers and remains in place if that later step fails.

### Interpreting results

Detailed mode compares a single 5 MB request with four simultaneous 1.25 MB requests over the same route. Parallel throughput uses the elapsed time of the group. The transfer rate excludes waiting for the first byte. A short HTTPS sample alone cannot establish a provider cap. SSH login does not switch the computer's network route. Pause background transfers and compare like-for-like tests with and without the VPN.

If large transfers stall, choose **Save MTU test copy** on the Speed test page. Select a single-peer client profile, then import the new file on the same device. It contains the same private key. Activate only one copy at a time. The source file and server remain unchanged.

### What This Software Does

- Connects to your VPS via SSH (password or private key)
- Installs and configures WireGuard VPN server on the VPS
- Enables IPv4 forwarding and configures NAT masquerading
- Generates a WireGuard client `.conf` file in a server-specific folder under Desktop/Urban-Cannon
- The `.conf` file is ready to import into the official WireGuard app

### What This Software Does NOT Do

- It does **not** connect to a VPN itself
- It does **not** use system NetworkExtension
- It does **not** include a built-in VPN client
- It does **not** send your VPS credentials, SSH keys, or WireGuard keys to any third party
- It does **not** modify SSH settings, cloud security groups, or SSH ports on your VPS
- It does **not** disable root login or change SSH access in any way

### Requirements

**On Your Computer:**

- macOS (prebuilt DMG for Apple Silicon) or Windows 10+
- Python 3.11 or later (if running from source)
- [WireGuard](https://www.wireguard.com/install/) (to import and use the generated config)

**On Your VPS:**

- Ubuntu 22.04, Ubuntu 24.04, or Debian 11+
- Python 3.9+ on the VPS, standard wg0.conf with one IPv4 subnet
- Root SSH access (or a user with passwordless `sudo`)
- UDP port **51820** (or your chosen WireGuard port) open in your VPS provider's firewall / security group

### How to Run from Source

**macOS:**

```bash
cd Urban-s-Cannon-VPS-Deployer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

**Windows:**

```bat
cd Urban-s-Cannon-VPS-Deployer
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Building for macOS

```bash
cd Urban-s-Cannon-VPS-Deployer
chmod +x build_macos.sh
./build_macos.sh
```

The `.app` will be at `dist/Urban's Cannon.app`

To create a DMG installer:

```bash
chmod +x create_dmg.sh
./create_dmg.sh
```

The `.dmg` will be at `dist/Urbans-Cannon-1.7.dmg`

### Building for Windows

**Prerequisites:** Python 3.11+, [Inno Setup 6+](https://jrsoftware.org/isinfo.php)

**Local Build:**

```bat
cd Urban-s-Cannon-VPS-Deployer
build_windows.bat
```

The `.exe` will be at `dist\Urban's Cannon\Urban's Cannon.exe`.

**Create Installer:**

```bat
iscc installer.iss
```

The installer will be at `dist\Urbans-Cannon-1.7-Windows-Setup.exe`.

**GitHub Actions (recommended):** Push a tag matching `v*-win` (e.g., `v1.0-win`) to trigger an automated build on GitHub Actions. The installer will be uploaded as a release asset.

### How to Use — Step by Step

1. **Open the app** — Double-click `Urban's Cannon` or run `python main.py`.
2. **Enter your VPS details:** VPS Host / IP (e.g., `1.2.3.4`), SSH Port (usually `22`), SSH username from your image, Authentication Method (Password or SSH Private Key).
3. **Click "Connect"** — Tests the SSH connection before making any changes.
4. **Enter a unique device name** and leave automatic IP selection enabled.
5. **Click "Deploy VPN" or "Add device"** — Automatically connects to your VPS, installs WireGuard, configures the server, and generates your client config on the Desktop.
6. **Find the `.conf` file** — Saved under `Desktop/Urban-Cannon/<host>_<ssh-port>/` as `<client-name>-wireguard.conf`.
7. **Import into WireGuard app** — Open WireGuard → "Import tunnel(s) from file..." → Select `.conf` → "Activate".
8. **Verify** that a website loads and the device shows a recent handshake.

### Troubleshooting

**SSH connection fails:** Make sure your VPS IP is correct, verify SSH port is not blocked, double-check username/password or SSH key, try `ssh root@your-vps-ip`.

**Deployment fails:** Check the app log for errors, ensure VPS runs Ubuntu 22.04+ or Debian 11+, make sure you have root/sudo access, run `apt update` manually on the VPS.

**WireGuard service won't start:**

```bash
systemctl status wg-quick@wg0 --no-pager
wg show
ip route
```

Common fixes:

```bash
systemctl restart wg-quick@wg0   # Restart service
modprobe wireguard               # Check kernel module
journalctl -u wg-quick@wg0 -n 50 --no-pager   # View logs
```

**VPN connects but websites don't load:** Ensure IPv4 forwarding is enabled (`sysctl net.ipv4.ip_forward` should be `1`), verify iptables rules are applied. **Most importantly: Check your VPS provider's firewall/security group.** Many providers (AWS, DigitalOcean, Vultr, Alibaba Cloud, Tencent Cloud) block UDP ports by default — add a rule to allow UDP 51820.

### Security Reminders

- **The generated `.conf` file contains your private key. Do not share it with anyone.**
- Deployment runs over SSH. The client private key stays local. Initial setup installs packages and configures iptables forwarding and NAT.
- SSH passwords are never saved to disk.
- WireGuard private keys are never shown in the GUI log.
- Only use this software on your own VPS.
- Never share your VPS root password.

### Tests

Run `python -m unittest discover -s tests -v` with the dependencies installed. The test suite uses an in-memory database, temporary profiles, and simulated server operations. Override `QT_SCALE_FACTOR` to check additional display scales.

### License

This project is provided as-is for personal use. Use at your own risk.

---

每个人都该有选择的权利 · Everyone deserves the right to choose — MenZenithRBowstringS
