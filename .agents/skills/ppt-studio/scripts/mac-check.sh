#!/bin/sh
# Read-only, works before Python is available. Invoke with /bin/sh, no chmod needed.
set -u
if [ "$(/usr/bin/uname -s 2>/dev/null)" != Darwin ]; then
    printf '%s\n' '请在实际制稿的 Mac 上运行此检查。' >&2
    exit 2
fi
os=$(SYSTEM_VERSION_COMPAT=0 /usr/bin/sw_vers -productVersion 2>/dev/null || :)
machine=$(/usr/bin/uname -m 2>/dev/null || :)
translated=$(/usr/sbin/sysctl -n sysctl.proc_translated 2>/dev/null || :)
arm=$(/usr/sbin/sysctl -n hw.optional.arm64 2>/dev/null || :)
brand=$(/usr/sbin/sysctl -n machdep.cpu.brand_string 2>/dev/null || :)
case "$os" in ''|*[!0-9.]*|.*|*.|*..*) os=unknown ;; esac
case "$translated" in 0|1) ;; *) translated=unknown ;; esac
case "$machine" in arm64|arm64e|x86_64) ;; *) machine=unknown ;; esac
chip=unknown
if [ "$translated" = 1 ] || [ "$arm" = 1 ] || [ "$machine" = arm64 ] || [ "$machine" = arm64e ]; then
    chip=arm64
else
    case "$brand" in
        Apple*) chip=arm64 ;;
        *Intel*) if [ "$machine" = x86_64 ]; then chip=x86_64; fi ;;
    esac
fi
if [ "${1:-}" = "--facts" ]; then
    printf 'version=%s\nprocess=%s\nhardware=%s\ntranslated=%s\n' "$os" "$machine" "$chip" "$translated"
    exit 0
fi
printf 'macOS %s · %s\n' "$os" "$chip"
if [ "$chip" = unknown ] || [ "$os" = unknown ]; then
    printf '%s\n' '先在苹果菜单的「关于本机」确认芯片和系统版本。信息不全时不选安装包。'
    exit 1
fi
if [ "$translated" = 1 ]; then
    printf '%s\n' '检测到 Rosetta，按 Apple 芯片选择原生软件。'
fi
printf '%s\n' '技能 ZIP 通用。先用现有 Python 3.10+，缺少时才到 https://www.python.org/downloads/macos/ 匹配兼容此系统的稳定版 universal2 .pkg。'
major=$(printf '%s' "$os" | /usr/bin/cut -d. -f1)
if [ "$major" -lt 11 ]; then
    printf '%s\n' '不要直接选当前 LibreOffice 安装包。可在已有演示软件中手动检查，或换机复核。'
else
    case "$chip" in
        arm64) office='macOS (Apple Silicon) · aarch64' ;;
        x86_64) office='macOS (Intel) · x86_64' ;;
    esac
    printf '仅缺少自动预览时才考虑 LibreOffice %s。下载页 https://www.libreoffice.org/download/\n' "$office"
fi
printf '%s\n' '下载前核对具体发行版的最低系统要求和来源。未下载或安装任何软件。'
