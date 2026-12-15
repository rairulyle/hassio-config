#!/bin/sh
set -eu

host="${1:-}"
action="${2:-}"
case "$host" in
  '' | *[!0-9.]*) echo "Invalid camera host: '$host'" >&2; exit 1 ;;
esac

secret() { sed -n "s/^$1: *//p" /config/secrets.yaml; }
url="http://$host/ISAPI/Image/channels/1/supplementLight"

isapi() {
  printf 'user = "%s:%s"\n' "$(secret cctv_username)" "$(secret cctv_password)" \
    | curl -fsS -m 10 --digest -K - "$@" "$url"
}

set_mode() {
  isapi -o /dev/null -X PUT \
    -d "<SupplementLight><supplementLightMode>$1</supplementLightMode></SupplementLight>"
}

case "$action" in
  on) set_mode colorVuWhiteLight ;;
  off) set_mode close ;;
  state) isapi | grep -q '<supplementLightMode>colorVuWhiteLight<' ;;
  *) echo "Usage: $0 <host> on|off|state" >&2; exit 1 ;;
esac
