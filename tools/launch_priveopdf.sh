#!/usr/bin/env bash
set -Eeuo pipefail
USER_UMASK="$(umask)"
umask 077

PROJECT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEBUG_LOG="${PRIVEOPDF_DEBUG_LOG:-0}"
MAX_LOG_BYTES=524288
MAX_LOG_FILES=5
readonly BROKER_HOME="/home/priveopdf"

if [[ "${1:-}" == "--debug-log" ]]; then
  DEBUG_LOG=1
  shift
fi

# F11: a path is masked to its end, spaces included: anything under the home
# directory (whatever the file name), any name ending in .pdf wherever it is
# (absolute or relative) and any other absolute path.
redact_stream() {
  sed -u -E \
    -e "s|${PROJECT//|/\\|}|<project>|g" \
    -e "s|${HOME//|/\\|}|~|g" \
    -e 's#((password|passwd|pwd|mot[[:space:]_-]*de[[:space:]_-]*passe)[[:space:]]*[:=][[:space:]]*)[^[:space:]]+#\1<redacted>#Ig' \
    -e 's#((client|customer|display_name|document_name)[[:space:]]*[:=][[:space:]]*)[^[:space:]]+#\1<redacted>#Ig' \
    -e 's#[^[:space:]]*(password|passwd|confidentiel|confidential)[^[:space:]]*#<redacted>#Ig' \
    -e 's#~(/[^/"'"'"'[:cntrl:]]*)+#<redacted-home-path>#g' \
    -e 's#(^|[[:space:]="'"'"'(])[^[:space:]"'"'"'(=]*(/[^/"'"'"'[:cntrl:]]*)*\.pdf#\1<redacted-pdf-path>#Ig' \
    -e 's#(^|[[:space:]="'"'"'(])/[^"'"'"'[:cntrl:]]+#\1<redacted-path>#g'
}

# F04: launched from the menu, there is no terminal; the reason is shown, in
# French, English or Spanish according to the desktop language.
notify_failure() {
  local message="$2"
  case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
    fr*) message="$1" ;;
    es*) message="${3:-$2}" ;;
  esac
  printf '%s\n' "$message" >&2
  if [[ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    return 0
  fi
  if command -v zenity >/dev/null 2>&1; then
    zenity --error --title='PriveoPDF' --text="$message" >/dev/null 2>&1 || true
  elif command -v notify-send >/dev/null 2>&1; then
    notify-send --urgency=critical 'PriveoPDF' "$message" >/dev/null 2>&1 || true
  fi
}

rotate_logs() {
  local log_file=$1
  [[ -f "$log_file" ]] || return 0
  local size
  size=$(stat -c '%s' "$log_file" 2>/dev/null || printf '0')
  ((size < MAX_LOG_BYTES)) && return 0
  local index
  for ((index = MAX_LOG_FILES - 1; index >= 1; index--)); do
    [[ -f "${log_file}.${index}" ]] && mv -f "${log_file}.${index}" "${log_file}.$((index + 1))"
  done
  mv -f "$log_file" "${log_file}.1"
}

enable_debug_log() {
  local state_root=${XDG_STATE_HOME:-"$HOME/.local/state"}
  local log_dir="$state_root/priveopdf"
  local log_file="$log_dir/launcher.log"
  install -d -m 0700 "$log_dir"
  rotate_logs "$log_file"
  : >>"$log_file"
  chmod 0600 "$log_file"
  exec > >(tee >(redact_stream >>"$log_file")) 2>&1
  printf '%s\n' "PriveoPDF debug logging enabled (sensitive values redacted)."
}

if [[ "${PRIVEOPDF_SOURCE_ONLY:-0}" == "1" ]]; then
  if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
    return 0
  fi
  exit 0
fi

if [[ "$DEBUG_LOG" == "1" ]]; then
  enable_debug_log
fi

if ! cd "$PROJECT"; then
  notify_failure "PriveoPDF ne peut pas démarrer : dossier du programme introuvable." \
    "PriveoPDF cannot start: program folder not found." \
    "PriveoPDF no puede iniciarse porque no se encontró la carpeta del programa."
  exit 1
fi

if [[ ! -x ".venv/bin/python" ]]; then
  notify_failure "PriveoPDF ne peut pas démarrer : installation incomplète (relancer l'installation)." \
    "PriveoPDF cannot start: incomplete installation (run the installation again)." \
    "La instalación de PriveoPDF está incompleta. Vuelva a instalar la aplicación."
  exit 1
fi

export PYTHONPATH=src

if [[ "$(uname -s)" != "Linux" ]]; then
  exec .venv/bin/python -P -m priveopdf.app.main "$@"
fi

if ! command -v bwrap >/dev/null 2>&1; then
  notify_failure "PriveoPDF ne peut pas démarrer sans son isolation : installer Bubblewrap (sudo apt install bubblewrap). Code : network_isolation_unavailable." \
    "PriveoPDF cannot start without its isolation: install Bubblewrap (sudo apt install bubblewrap). Code: network_isolation_unavailable." \
    "PriveoPDF necesita aislamiento. Instale Bubblewrap (sudo apt install bubblewrap). Código network_isolation_unavailable."
  exit 78
fi
if ! bwrap --die-with-parent --unshare-net --ro-bind / / -- /bin/true 2>/dev/null; then
  notify_failure "PriveoPDF ne peut pas démarrer : Bubblewrap ne peut pas isoler le réseau sur cet ordinateur. Code : network_isolation_unavailable." \
    "PriveoPDF cannot start: Bubblewrap cannot isolate the network on this computer. Code: network_isolation_unavailable." \
    "PriveoPDF no puede iniciarse porque Bubblewrap no puede aislar la red en este equipo. Código network_isolation_unavailable."
  exit 78
fi

RUNTIME_BASE="${XDG_RUNTIME_DIR:-/tmp}"
if [[ ! -d "$RUNTIME_BASE" || ! -O "$RUNTIME_BASE" ]]; then
  RUNTIME_BASE="/tmp"
fi
RUNTIME_BASE="$(cd "$RUNTIME_BASE" && pwd -P)"
# N7: SIGKILL skips the exit trap below. A running session holds the lock of its
# folder; only a folder of this user whose lock is free is a dead session.
for stale in "$RUNTIME_BASE"/priveopdf-runtime.????????; do
  [[ -d "$stale" && ! -L "$stale" && -O "$stale" && -f "$stale/session.lock" ]] || continue
  # The lock goes last: a folder that could not be emptied is tried again next time.
  (flock -n 9 && find "$stale" -mindepth 1 -maxdepth 1 ! -name session.lock -exec rm -rf -- {} + &&
    rm -rf -- "$stale") 9<"$stale/session.lock" || true
done
SESSION_DIR="$(mktemp -d "$RUNTIME_BASE/priveopdf-runtime.XXXXXXXX")"
chmod 0700 "$SESSION_DIR"
# Locked before it gets its final name: another start never sees it unlocked.
# Closed for every child, or an orphaned helper would keep a dead session alive.
exec {SESSION_LOCK}>"$SESSION_DIR/session.new"
flock -n "$SESSION_LOCK"
mv -- "$SESSION_DIR/session.new" "$SESSION_DIR/session.lock"
BROKER_SOCKET="$SESSION_DIR/ipc/update-broker.sock"
BROKER_PID=""
MEMORY_BROKER_PID=""
OPENER_PID=""
PRINT_PID=""
SCANNER_PID=""
PORTAL_PID=""
FILTER_PID=""
ASSOCIATION_PID=""
A11Y_PID=""
BROKER_GIT_ASKPASS=""

prepare_broker_github_askpass() {
  # Public snapshots omit the private updater and never need GitHub credentials.
  [[ -e "$PROJECT/.git" && -f "$PROJECT/tools/update_from_github.sh" ]] || return 1
  local gh_bin=""
  local token_file="$SESSION_DIR/broker-home/github-token"
  local askpass_file="$SESSION_DIR/broker-home/github-askpass.sh"
  local candidate
  for candidate in /usr/bin/gh /usr/local/bin/gh; do
    if [[ -f "$candidate" && -x "$candidate" && ! -L "$candidate" ]]; then
      gh_bin="$candidate"
      break
    fi
  done
  [[ -n "$gh_bin" ]] || return 1
  if ! /usr/bin/env -u GH_TOKEN -u GITHUB_TOKEN \
    "$gh_bin" auth token >"$token_file" 2>/dev/null; then
    rm -f -- "$token_file"
    return 1
  fi
  [[ -s "$token_file" && "$(stat -c '%s' "$token_file")" -le 4096 ]] || {
    rm -f -- "$token_file"
    return 1
  }
  chmod 0600 "$token_file"
  # shellcheck disable=SC2016 # $1 belongs to the generated AskPass script
  printf '%s\n' \
    '#!/bin/sh' \
    'case "$1" in' \
    '  *Username*) printf "%s\\n" "x-access-token" ;;' \
    "  *Password*) exec /bin/cat '$BROKER_HOME/github-token' ;;" \
    '  *) exit 1 ;;' \
    'esac' >"$askpass_file"
  chmod 0700 "$askpass_file"
  BROKER_GIT_ASKPASS="$BROKER_HOME/github-askpass.sh"
}

stop_helpers() {
  local pid
  for pid in "$BROKER_PID" "$MEMORY_BROKER_PID" "$OPENER_PID" "$PRINT_PID" "$SCANNER_PID" "$PORTAL_PID" "$FILTER_PID" "$ASSOCIATION_PID" "$A11Y_PID"; do
    [[ -n "$pid" ]] || continue
    kill "$pid" >/dev/null 2>&1 || true
    wait "$pid" >/dev/null 2>&1 || true
  done
}

# shellcheck disable=SC2317,SC2329 # invoked indirectly by the EXIT/signal traps below
cleanup_runtime() {
  local status=$?
  trap - EXIT INT TERM HUP
  stop_helpers
  # The lock goes last: the next start can finish an incomplete removal.
  if find "$SESSION_DIR" -mindepth 1 -maxdepth 1 ! -name session.lock -exec rm -rf -- {} +; then
    rm -rf -- "$SESSION_DIR" || true
  fi
  exit "$status"
}
trap cleanup_runtime EXIT INT TERM HUP

install -d -m 0700 \
  "$SESSION_DIR/ipc" \
  "$SESSION_DIR/memory-ipc" \
  "$SESSION_DIR/broker-home" \
  "$SESSION_DIR/broker-home/cache" \
  "$SESSION_DIR/broker-home/config" \
  "$SESSION_DIR/broker-home/data" \
  "$SESSION_DIR/broker-home/state" \
  "$SESSION_DIR/broker-tmp" \
  "$SESSION_DIR/document-tmp" \
  "$SESSION_DIR/document-tmp/priveopdf-ipc"

prepare_broker_github_askpass || true

BROKER_COMMAND=(
  bwrap
  --die-with-parent
  --new-session
  --unshare-ipc
  --unshare-pid
  --unshare-uts
  --proc /proc
  --dev /dev
  --dir /app
  --bind "$PROJECT" /app
  --dir /run
  --dir /run/priveopdf
  --bind "$SESSION_DIR/ipc" /run/priveopdf
  --dir /home
  --dir "$BROKER_HOME"
  --bind "$SESSION_DIR/broker-home" "$BROKER_HOME"
  --bind "$SESSION_DIR/broker-tmp" /tmp
  --ro-bind /usr /usr
  --ro-bind /bin /bin
  --clearenv
  --setenv HOME "$BROKER_HOME"
  --setenv LANG C.UTF-8
  --setenv LC_ALL C.UTF-8
  --setenv PATH /app/.venv/bin:/usr/bin:/bin
  --setenv PYTHONPATH /app/src
  --setenv TMPDIR /tmp
  --setenv PRIVEOPDF_PACKAGE_STAGE 1
  --setenv XDG_CACHE_HOME "$BROKER_HOME/cache"
  --setenv XDG_CONFIG_HOME "$BROKER_HOME/config"
  --setenv XDG_DATA_HOME "$BROKER_HOME/data"
  --setenv XDG_RUNTIME_DIR /run/priveopdf
  --setenv XDG_STATE_HOME "$BROKER_HOME/state"
)
if [[ -n "$BROKER_GIT_ASKPASS" ]]; then
  BROKER_COMMAND+=(--setenv PRIVEOPDF_UPDATE_GIT_ASKPASS "$BROKER_GIT_ASKPASS")
fi
for system_path in /lib /lib64; do
  [[ -e "$system_path" ]] && BROKER_COMMAND+=(--ro-bind "$system_path" "$system_path")
done
BROKER_COMMAND+=(--dir /etc)
for system_path in /etc/hosts /etc/nsswitch.conf /etc/resolv.conf /etc/ssl; do
  [[ -e "$system_path" ]] && BROKER_COMMAND+=(--ro-bind "$system_path" "$system_path")
done
# Mount only the selected display endpoints; do not pass the desktop runtime
# directory or its session-bus/agent sockets through these display bindings.
DISPLAY_MOUNTS=(--perms 0700 --dir /run/priveopdf-display)
DISPLAY_ENV=(--setenv XDG_RUNTIME_DIR /run/priveopdf-display)
if [[ "${DISPLAY:-}" =~ ^(unix)?:([0-9]+)(\.[0-9]+)?$ ]]; then
  X11_SOCKET="/tmp/.X11-unix/X${BASH_REMATCH[2]}"
  if [[ -S "$X11_SOCKET" ]]; then
    DISPLAY_MOUNTS+=(--ro-bind "$X11_SOCKET" "$X11_SOCKET")
    DISPLAY_ENV+=(--setenv DISPLAY "$DISPLAY")
    DISPLAY_AUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
    if [[ -f "$DISPLAY_AUTHORITY" ]]; then
      DISPLAY_MOUNTS+=(--ro-bind "$DISPLAY_AUTHORITY" /run/priveopdf-display/Xauthority)
      DISPLAY_ENV+=(--setenv XAUTHORITY /run/priveopdf-display/Xauthority)
    fi
  fi
fi
if [[ -n "${WAYLAND_DISPLAY:-}" ]]; then
  if [[ "$WAYLAND_DISPLAY" == /* ]]; then
    WAYLAND_SOCKET="$WAYLAND_DISPLAY"
  else
    WAYLAND_SOCKET="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/$WAYLAND_DISPLAY"
  fi
  if [[ -S "$WAYLAND_SOCKET" ]]; then
    DISPLAY_MOUNTS+=(--ro-bind "$WAYLAND_SOCKET" /run/priveopdf-display/wayland.sock)
    DISPLAY_ENV+=(--setenv WAYLAND_DISPLAY wayland.sock)
  fi
fi
if [[ -n "${QT_QPA_PLATFORM:-}" ]]; then
  DISPLAY_ENV+=(--setenv QT_QPA_PLATFORM "$QT_QPA_PLATFORM")
fi
BROKER_COMMAND+=("${DISPLAY_MOUNTS[@]}" "${DISPLAY_ENV[@]}")
BROKER_COMMAND+=(
  --
  /app/.venv/bin/python -P -m priveopdf.app.network_broker
  --socket /run/priveopdf/update-broker.sock
  --project-root /app
)
"${BROKER_COMMAND[@]}" {SESSION_LOCK}>&- &
BROKER_PID=$!

for _attempt in {1..100}; do
  [[ -S "$BROKER_SOCKET" ]] && break
  kill -0 "$BROKER_PID" >/dev/null 2>&1 || {
    printf '%s\n' "Erreur : le broker de mise à jour isolé n'a pas démarré." >&2
    exit 78
  }
  sleep 0.05
done
[[ -S "$BROKER_SOCKET" ]] || {
  printf '%s\n' "Erreur : le broker de mise à jour isolé est indisponible." >&2
  exit 78
}

# Separate, network-isolated memory helper; never reuse the update broker.
# Its absence blocks photocopy only, preserving the other PDF tools.
"$PROJECT/.venv/bin/python" -P -m priveopdf.workers.render_memory_broker \
  --socket "$SESSION_DIR/memory-ipc/memory.sock" >/dev/null 2>&1 {SESSION_LOCK}>&- &
MEMORY_BROKER_PID=$!
for _attempt in {1..100}; do
  [[ -S "$SESSION_DIR/memory-ipc/memory.sock" ]] && break
  kill -0 "$MEMORY_BROKER_PID" >/dev/null 2>&1 || break
  sleep 0.02
done

# The document process never sees CUPS. Only this offline helper can submit
# a verified image copy to a direct local queue after its own confirmation.
if [[ -S /run/cups/cups.sock && -x /usr/bin/lpstat && -x /usr/bin/lp && -x /usr/bin/zenity ]]; then
  install -d -m 0700 "$SESSION_DIR/document-tmp/priveopdf-print"
  PRINT_COMMAND=(
    bwrap --die-with-parent --new-session --unshare-net --unshare-ipc --unshare-pid --unshare-uts
    --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run
    --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind "$PROJECT/src" /app/src
    --ro-bind /run/cups/cups.sock /run/cups/cups.sock
    --bind "$SESSION_DIR/document-tmp/priveopdf-print" /tmp/priveopdf-print
    --clearenv --setenv HOME /tmp --setenv LANG C.UTF-8 --setenv LC_ALL C.UTF-8
    --setenv PRIVEOPDF_DOCUMENT_SANDBOX 1 --setenv PATH /usr/bin:/bin
    --setenv PYTHONPATH /app/src --setenv PYTHONDONTWRITEBYTECODE 1
  )
  for system_path in /lib /lib64 /etc/fonts /etc/passwd; do
    [[ -e "$system_path" ]] && PRINT_COMMAND+=(--ro-bind "$system_path" "$system_path")
  done
  PRINT_COMMAND+=("${DISPLAY_MOUNTS[@]}" "${DISPLAY_ENV[@]}" -- /usr/bin/python3 -P -m priveopdf.app.print_service)
  "${PRINT_COMMAND[@]}" >/dev/null 2>&1 {SESSION_LOCK}>&- &
  PRINT_PID=$!
fi

# A separate SANE helper alone receives USB access, with no network, user home,
# CUPS or desktop bus. It waits for a request before discovering any device.
if [[ -d /dev/bus/usb && -x /usr/bin/scanimage && -x /usr/bin/zenity ]]; then
  install -d -m 0700 "$SESSION_DIR/document-tmp/priveopdf-scan"
  SCANNER_COMMAND=(
    bwrap --die-with-parent --new-session --unshare-net --unshare-ipc --unshare-pid --unshare-uts
    --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run
    --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind "$PROJECT/src" /app/src
    --dev-bind /dev/bus/usb /dev/bus/usb
    --bind "$SESSION_DIR/document-tmp/priveopdf-scan" /tmp/priveopdf-scan
    --clearenv --setenv HOME /tmp --setenv LANG C.UTF-8 --setenv LC_ALL C.UTF-8
    --setenv PRIVEOPDF_DOCUMENT_SANDBOX 1 --setenv PATH /usr/bin:/bin
    --setenv PYTHONPATH /app/src --setenv PYTHONDONTWRITEBYTECODE 1
  )
  for system_path in /lib /lib64 /etc/fonts /etc/passwd; do
    [[ -e "$system_path" ]] && SCANNER_COMMAND+=(--ro-bind "$system_path" "$system_path")
  done
  # libusb on Mint uses libudev to enumerate devices. The entries are
  # symlinks into the USB trees. Do not expose the rest of sysfs or udev.
  if [[ -d /sys/bus/usb/devices ]]; then
    SCANNER_COMMAND+=(--ro-bind /sys/bus/usb/devices /sys/bus/usb/devices)
    for hub in /sys/bus/usb/devices/usb[0-9]*; do
      [[ -L "$hub" ]] || continue
      usb_root="$(readlink -e -- "$hub")" || continue
      [[ "$usb_root" =~ ^/sys/devices/.+/usb[0-9]+$ ]] || continue
      SCANNER_COMMAND+=(--ro-bind "$usb_root" "$usb_root")
    done
  fi
  for driver in avision canon_dr canon_lide70 epson epson2 epsonds genesys hp5400 pixma plustek snapscan xerox_mfp; do
    profile="/etc/sane.d/$driver.conf"
    [[ -f "$profile" && ! -L "$profile" ]] && SCANNER_COMMAND+=(--ro-bind "$profile" "/profiles/$driver.conf")
  done
  SCANNER_COMMAND+=("${DISPLAY_MOUNTS[@]}" "${DISPLAY_ENV[@]}" -- /usr/bin/python3 -P -m priveopdf.app.scanner_service)
  "${SCANNER_COMMAND[@]}" >/dev/null 2>&1 {SESSION_LOCK}>&- &
  SCANNER_PID=$!
fi

# The DEV-only broker accepts empty markers and can change just the PDF default.
# No desktop bus, document, arbitrary command, helper arguments or network.
association_config="${XDG_CONFIG_HOME:-$HOME/.config}"
association_data="${XDG_DATA_HOME:-$HOME/.local/share}"
if [[ "${PRIVEOPDF_DEV:-0}" == 1 && "${PRIVEOPDF_BETA:-0}" != 1 &&
      -f "$PROJECT/docs/release/PUBLIC_SOURCE_OWNER_DECISIONS.md" &&
      -x /usr/bin/gio && -x /usr/bin/zenity &&
      "$association_config" == /* && "$association_config" != / && -O "$association_config" &&
      -d "$association_config" && ! -L "$association_config" &&
      "$association_data" == /* && -d "$association_data/applications" ]]; then
  install -d -m 0700 "$SESSION_DIR/document-tmp/priveopdf-default"
  ASSOCIATION_COMMAND=(
    bwrap --die-with-parent --new-session --unshare-net --unshare-ipc --unshare-pid --unshare-uts
    --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run
    --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind "$PROJECT/src" /app/src
    --ro-bind "$PROJECT/priveopdf-dev.desktop.in" "$PROJECT/priveopdf-dev.desktop.in"
    --ro-bind "$PROJECT/tools/launch_priveopdf_dev.sh" "$PROJECT/tools/launch_priveopdf_dev.sh"
    --ro-bind "$PROJECT/tools/launch_priveopdf.sh" "$PROJECT/tools/launch_priveopdf.sh"
    --bind "$association_config" /profile
    --ro-bind "$association_data/applications" "$association_data/applications"
    --bind "$SESSION_DIR/document-tmp/priveopdf-default" /tmp/priveopdf-default
    --clearenv --setenv HOME /tmp --setenv LANG C.UTF-8 --setenv LC_ALL C.UTF-8
    --setenv PRIVEOPDF_DOCUMENT_SANDBOX 1 --setenv PATH /usr/local/bin:/usr/bin:/bin
    --setenv PYTHONPATH /app/src --setenv PYTHONDONTWRITEBYTECODE 1
    --setenv XDG_CURRENT_DESKTOP "${XDG_CURRENT_DESKTOP:-}"
    --setenv XDG_CONFIG_HOME /profile --setenv XDG_DATA_HOME "$association_data"
    --setenv XDG_DATA_DIRS "${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
    --setenv XDG_CONFIG_DIRS "${XDG_CONFIG_DIRS:-/etc/xdg}"
  )
  for system_path in /lib /lib64 /etc/fonts /etc/passwd /etc/xdg /opt /var/lib/flatpak/exports/share; do
    [[ -e "$system_path" ]] && ASSOCIATION_COMMAND+=(--ro-bind "$system_path" "$system_path")
  done
  ASSOCIATION_COMMAND+=("${DISPLAY_MOUNTS[@]}" "${DISPLAY_ENV[@]}" -- /usr/bin/python3 -P -m priveopdf.app.pdf_association "$PROJECT")
  "${ASSOCIATION_COMMAND[@]}" >/dev/null 2>&1 {SESSION_LOCK}>&- &
  ASSOCIATION_PID=$!
fi

# A separate, offline confirmation broker gets a two-method desktop portal.
# Neither this socket nor the attachment staging area reaches document code.
if [[ -x /usr/bin/xdg-dbus-proxy && -d /usr/lib/python3/dist-packages/gi &&
      "$RUNTIME_BASE" != /tmp && -S "$RUNTIME_BASE/bus" && -O "$RUNTIME_BASE/bus" ]]; then
  /usr/bin/xdg-dbus-proxy "unix:path=$RUNTIME_BASE/bus" "$SESSION_DIR/reader-portal.sock" --filter \
    --call=org.freedesktop.portal.Desktop=org.freedesktop.portal.OpenURI.OpenURI@/org/freedesktop/portal/desktop \
    --call=org.freedesktop.portal.Desktop=org.freedesktop.portal.Email.ComposeEmail@/org/freedesktop/portal/desktop \
    >/dev/null 2>&1 {SESSION_LOCK}>&- &
  FILTER_PID=$!
  for _attempt in {1..20}; do
    [[ -S "$SESSION_DIR/reader-portal.sock" ]] && break
    kill -0 "$FILTER_PID" >/dev/null 2>&1 || break
    sleep 0.01
  done
  if [[ -S "$SESSION_DIR/reader-portal.sock" ]]; then
    install -d -m 0700 "$SESSION_DIR/reader" "$SESSION_DIR/attachments"
    PORTAL_COMMAND=(
      bwrap --die-with-parent --new-session --unshare-net --unshare-ipc --unshare-pid --unshare-uts
      --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run
      --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind "$PROJECT/src" /app/src
      --ro-bind "$SESSION_DIR/reader-portal.sock" /run/reader-portal.sock
      --bind "$SESSION_DIR/reader" /tmp/priveopdf-reader
      --bind "$SESSION_DIR/attachments" "$SESSION_DIR/attachments"
      --clearenv --setenv HOME /tmp --setenv LANG C.UTF-8 --setenv LC_ALL C.UTF-8
      --setenv PRIVEOPDF_DOCUMENT_SANDBOX 1 --setenv PATH /usr/bin:/bin
      --setenv PYTHONPATH /app/src --setenv PYTHONDONTWRITEBYTECODE 1
    )
    for system_path in /lib /lib64 /etc/fonts /etc/passwd; do
      [[ -e "$system_path" ]] && PORTAL_COMMAND+=(--ro-bind "$system_path" "$system_path")
    done
    PORTAL_COMMAND+=("${DISPLAY_MOUNTS[@]}" "${DISPLAY_ENV[@]}" -- /usr/bin/python3 -P -m priveopdf.app.reader_portal "$SESSION_DIR/attachments")
    "${PORTAL_COMMAND[@]}" >/dev/null 2>&1 {SESSION_LOCK}>&- &
    PORTAL_PID=$!
  fi
fi

# Outside every sandbox: opens only the release page the broker verified and the
# email draft confirmed above, with the user's own programs and desktop settings
# (src/priveopdf/app/release_opener.py). Thunderbird may outlive PriveoPDF and
# save the user's files, so it gets the user's umask back. The Beta has its own XDG
# folders, where the user's default programs are not written.
(
  umask "$USER_UMASK"
  [[ -z "${PRIVEOPDF_BETA:-}" ]] || unset XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME
  exec "$PROJECT/.venv/bin/python" -P -m priveopdf.app.release_opener \
    --dir "$SESSION_DIR/ipc" --attachments "$SESSION_DIR/attachments"
) >/dev/null 2>&1 {SESSION_LOCK}>&- &
OPENER_PID=$!

for xdg_variable in XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME; do
  xdg_value="${!xdg_variable:-}"
  if [[ -n "$xdg_value" ]]; then
    install -d -m 0700 "$xdg_value"
  fi
done

DOCUMENT_COMMAND=(
  bwrap
  --die-with-parent
  --new-session
  --unshare-net
  --unshare-ipc
  --unshare-pid
  --unshare-uts
  --ro-bind / /
  --proc /proc
  --dev /dev
  --bind "$HOME" "$HOME"
  --bind "$SESSION_DIR/document-tmp" /tmp
  --tmpfs /run
  --ro-bind "$BROKER_SOCKET" /tmp/priveopdf-ipc/update-broker.sock
  # Hide the host-side session even if XDG_RUNTIME_DIR points inside HOME.
  --tmpfs "$SESSION_DIR"
  --clearenv
  --setenv HOME "$HOME"
  --setenv LANG "${LANG:-C.UTF-8}"
  --setenv LC_ALL "${LC_ALL:-C.UTF-8}"
  --setenv PATH "$PROJECT/.venv/bin:/usr/bin:/bin"
  --setenv PRIVEOPDF_DOCUMENT_SANDBOX 1
  --setenv PRIVEOPDF_UPDATE_BROKER_SOCKET /tmp/priveopdf-ipc/update-broker.sock
  --setenv PYTHONPATH "$PROJECT/src"
  --setenv TMPDIR /tmp
)
for variable in \
  QT_SCALE_FACTOR \
  XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME \
  PRIVEOPDF_DEV PRIVEOPDF_OPEN_DIR \
  PRIVEOPDF_BETA PRIVEOPDF_BETA_ROOT PRIVEOPDF_BETA_DIR \
  PRIVEOPDF_BETA_INTEGRATION_MANIFEST PRIVEOPDF_BETA_CHECKLIST_STATE; do
  value="${!variable:-}"
  [[ -n "$value" ]] && DOCUMENT_COMMAND+=(--setenv "$variable" "$value")
done
if [[ -d "$SESSION_DIR/reader" ]]; then
  DOCUMENT_COMMAND+=(--bind "$SESSION_DIR/reader" /tmp/priveopdf-reader)
fi
if [[ -S "$SESSION_DIR/memory-ipc/memory.sock" ]]; then
  DOCUMENT_COMMAND+=(
    --ro-bind "$SESSION_DIR/memory-ipc/memory.sock" /tmp/priveopdf-ipc/memory.sock
    --setenv PRIVEOPDF_RENDER_BROKER_SOCKET /tmp/priveopdf-ipc/memory.sock
  )
fi
# Only verified private language packs supplement the host. No host files
# are changed, and a distribution model always takes precedence.
tessdata=/usr/share/tesseract-ocr/5/tessdata
private_models=()
if [[ -d "$tessdata" && -d "$PROJECT/.venv/opt/tessdata" ]]; then
  while read -r code size digest; do
    model="$PROJECT/.venv/opt/tessdata/$code.traineddata"
    target="$tessdata/$code.traineddata"
    if [[ ! -e "$target" && ! -L "$target" && -f "$model" && ! -L "$model" ]] \
        && [[ "$(stat -c %s -- "$model")" == "$size" ]] \
        && [[ "$(sha256sum -- "$model" | cut -d' ' -f1)" == "$digest" ]]; then
      private_models+=(--ro-bind "$model" "$target")
    fi
  done <<'MODEL_HASHES'
ara 1432056 e3206d3dc87fd50c24a0fb9f01838615911d25168f4e64415244b67d2bb3e729
chi_sim 2469156 a5fcb6f0db1e1d6d8522f39db4e848f05984669172e584e8d76b6b3141e1f730
deu 1525436 19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d
ita 2701314 b8f89e1e785118dac4d51ae042c029a64edb5c3ee42ef73027a6d412748d8827
jpn 2471260 1f5de9236d2e85f5fdf4b3c500f2d4926f8d9449f28f5394472d9e8d83b91b4d
nld 6050296 ced0e5e046a84c908a6aa7accbef9a232c4a5d9a8276691b81c6ee64d02963f6
pol 4765518 c4476cdbc0e33d898d32345122b7be1cbf85ace15f920f06c7714756e1ef79b2
por 1982756 c4932b937207a9514b7514d518b931a99938c02a28a5a5a553f8599ed58b7deb
ron 2376323 9adfde6b51ba4b97efd10ea37c3070fd3fc2bad7815e81f5c3c198cd96216cc9
rus 3861738 e16e5e036cce1d9ec2b00063cf8b54472625b9e14d893a169e2b0dedeb4df225
spa 2294433 6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464
ukr 3825102 d59e53e2bded32f4445f124b4b00240fcac7e8044c003ab822ccb94f0b3db59b
MODEL_HASHES
fi
if (( ${#private_models[@]} )); then
  DOCUMENT_COMMAND+=(--tmpfs "$tessdata")
  for model_part in "$tessdata"/*; do
    [[ -e "$model_part" ]] && DOCUMENT_COMMAND+=(--ro-bind "$model_part" "$model_part")
  done
  DOCUMENT_COMMAND+=("${private_models[@]}" --remount-ro "$tessdata")
fi
# Only expose the filtered accessibility bus when the desktop reader is enabled.
# Never mount the user's session bus, or an arbitrary address from the environment.
a11y="$RUNTIME_BASE/at-spi/bus"
if [[ "$RUNTIME_BASE" != /tmp && -x /usr/bin/xdg-dbus-proxy &&
      -d "$RUNTIME_BASE/at-spi" && -O "$RUNTIME_BASE/at-spi" && ! -L "$RUNTIME_BASE/at-spi" &&
      -S "$a11y" && -O "$a11y" && ! -L "$a11y" &&
      "$RUNTIME_BASE" =~ ^/[a-zA-Z0-9._/-]+$ ]] &&
    { [[ "${QT_LINUX_ACCESSIBILITY_ALWAYS_ON:-}" == 1 ]] ||
      [[ "$(/usr/bin/gsettings get org.gnome.desktop.a11y.applications screen-reader-enabled 2>/dev/null || true)" == true ]]; }; then
  /usr/bin/xdg-dbus-proxy "unix:path=$a11y" "$SESSION_DIR/accessibility.sock" --filter \
    --call=org.a11y.atspi.Registry=org.a11y.atspi.Socket.Embed@/org/a11y/atspi/accessible/root \
    --call=org.a11y.atspi.Registry=org.a11y.atspi.Registry.GetRegisteredEvents@/org/a11y/atspi/registry \
    --broadcast=org.a11y.atspi.Registry=org.a11y.atspi.Registry.EventListenerRegistered@/org/a11y/atspi/registry \
    --broadcast=org.a11y.atspi.Registry=org.a11y.atspi.Registry.EventListenerDeregistered@/org/a11y/atspi/registry \
    >/dev/null 2>&1 {SESSION_LOCK}>&- &
  A11Y_PID=$!
  for _attempt in {1..25}; do
    [[ -S "$SESSION_DIR/accessibility.sock" ]] && break
    kill -0 "$A11Y_PID" >/dev/null 2>&1 || break
    sleep 0.01
  done
  if [[ -S "$SESSION_DIR/accessibility.sock" ]]; then
    DOCUMENT_COMMAND+=(
      --ro-bind "$SESSION_DIR/accessibility.sock" /run/priveopdf-atspi.sock
      --setenv AT_SPI_BUS_ADDRESS unix:path=/run/priveopdf-atspi.sock
      --setenv QT_LINUX_ACCESSIBILITY_ALWAYS_ON 1
    )
  fi
fi
DOCUMENT_COMMAND+=("${DISPLAY_MOUNTS[@]}" "${DISPLAY_ENV[@]}")
DOCUMENT_COMMAND+=(-- "$PROJECT/.venv/bin/python" -P -m priveopdf.app.main "$@")

set +e
"${DOCUMENT_COMMAND[@]}" {SESSION_LOCK}>&-
DOCUMENT_STATUS=$?
set -e

SOURCE_REQUEST="$SESSION_DIR/ipc/source-install.request"
if [[ -e "$SOURCE_REQUEST" || -L "$SOURCE_REQUEST" ]]; then
  [[ -f "$SOURCE_REQUEST" && ! -L "$SOURCE_REQUEST" && -O "$SOURCE_REQUEST" ]] || {
    printf '%s\n' "Erreur : demande de mise à jour invalide." >&2
    exit 78
  }
  [[ "$(stat -c '%a' "$SOURCE_REQUEST")" == "600" ]] || {
    printf '%s\n' "Erreur : permissions de mise à jour invalides." >&2
    exit 78
  }
  [[ "$(stat -c '%s' "$SOURCE_REQUEST")" -le 64 ]] || {
    printf '%s\n' "Erreur : demande de mise à jour trop grande." >&2
    exit 78
  }
  mapfile -t SOURCE_REQUEST_LINES <"$SOURCE_REQUEST"
  [[ "${#SOURCE_REQUEST_LINES[@]}" -eq 2 ]] || {
    printf '%s\n' "Erreur : format de mise à jour invalide." >&2
    exit 78
  }
  SOURCE_PARENT_PID="${SOURCE_REQUEST_LINES[0]}"
  SOURCE_TARGET_REVISION="${SOURCE_REQUEST_LINES[1]}"
  [[ "$SOURCE_PARENT_PID" =~ ^[1-9][0-9]*$ ]] || exit 78
  [[ "$SOURCE_TARGET_REVISION" =~ ^[0-9a-f]{40}$ ]] || exit 78

  stop_helpers
  rm -rf -- "$SESSION_DIR"
  trap - EXIT INT TERM HUP

  HELPER_ENV=(
    /usr/bin/env -i
    HOME="$HOME"
    LANG="${LANG:-C.UTF-8}"
    LC_ALL="${LC_ALL:-C.UTF-8}"
    PATH="$PROJECT/.venv/bin:/usr/bin:/bin"
    PYTHONPATH="$PROJECT/src"
  )
  for variable in \
    DISPLAY XAUTHORITY WAYLAND_DISPLAY QT_QPA_PLATFORM QT_SCALE_FACTOR \
    XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_RUNTIME_DIR XDG_STATE_HOME \
    XDG_CONFIG_DIRS XDG_CURRENT_DESKTOP XDG_DATA_DIRS PRIVEOPDF_DEV PRIVEOPDF_BETA; do
    value="${!variable:-}"
    [[ -n "$value" ]] && HELPER_ENV+=("$variable=$value")
  done
  # This helper restarts the app, and keeps its own files private without this umask.
  umask "$USER_UMASK"
  exec "${HELPER_ENV[@]}" "$PROJECT/.venv/bin/python" -P \
    -m priveopdf.app.source_update_helper \
    --parent-pid "$SOURCE_PARENT_PID" \
    --target-revision "$SOURCE_TARGET_REVISION"
fi

# No path is received from the document process. Stop the network writer,
# independently recheck the signed offer and ask before handing it to the user.
OFFER="$SESSION_DIR/broker-home/cache/offer"
if [[ "$DOCUMENT_STATUS" == 0 && -f "$OFFER/manifest.json" && ! -L "$OFFER" ]]; then
  kill "$BROKER_PID" 2>/dev/null || true
  wait "$BROKER_PID" 2>/dev/null || true
  BROKER_PID=""
  "$PROJECT/.venv/bin/python" -P -m priveopdf.app.package_offer "$OFFER" || true
fi
exit "$DOCUMENT_STATUS"
