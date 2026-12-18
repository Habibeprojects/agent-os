#!/bin/bash
# wifi-check.sh - read-only check of whatever network this Mac is on. Changes nothing.
#
# Usage: bash wifi-check.sh [label] [output-folder] [--no-speed]
#   label          short name for this run: home-before, cafe, after-channel-149 (default: check)
#   output-folder  where reports and history.csv go (default: $WIFI_CHECK_DIR, else ~/wifi-check)
#   --no-speed     skip the speed test (one test moves several hundred MB: skip on a hotspot or metered line)
#
# Prints a summary and flags, writes the full report, appends one line to history.csv.
# Exit codes: 0 report written, 1 cannot write the output folder, 2 not connected to a network.

SPEED=1
POS=()
for arg in "$@"; do
  case "${arg}" in
    --no-speed) SPEED=0 ;;
    --*) echo "ERROR: unknown option ${arg} (only --no-speed exists)"; exit 1 ;;
    *) POS+=("${arg}") ;;
  esac
done

LABEL="$(printf '%s' "${POS[0]:-check}" | tr -c 'A-Za-z0-9._-' '-')"
OUT_DIR="${POS[1]:-${WIFI_CHECK_DIR:-${HOME}/wifi-check}}"
STAMP="$(date +%Y%m%d-%H%M%S)"
mkdir -p "${OUT_DIR}" 2>/dev/null
if [ ! -w "${OUT_DIR}" ]; then
  echo "ERROR: cannot write to ${OUT_DIR}. Pass another output folder as the second argument."
  exit 1
fi
REPORT="${OUT_DIR}/report-${STAMP}-${LABEL}.txt"
HISTORY="${OUT_DIR}/history.csv"
TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

section() { printf '\n===== %s =====\n' "$1" >> "${REPORT}"; }
less_than() { awk -v a="$1" -v b="$2" 'BEGIN{exit !(a != "" && a + 0 < b + 0)}'; }
more_than() { awk -v a="$1" -v b="$2" 'BEGIN{exit !(a != "" && a + 0 > b + 0)}'; }

echo "wifi-check ${LABEL} ${STAMP}" > "${REPORT}"

# ---------- basics ----------
DEV="$(networksetup -listallhardwareports 2>/dev/null | awk '/Wi-Fi|AirPort/{getline; print $2; exit}')"
DEV="${DEV:-en0}"
GW="$(route -n get default 2>/dev/null | awk '/gateway:/{print $2}')"
DEFAULT_IF="$(route -n get default 2>/dev/null | awk '/interface:/{print $2}')"
IP="$(ipconfig getifaddr "${DEV}" 2>/dev/null)"
DNS="$(scutil --dns 2>/dev/null | awk '/nameserver\[[0-9]+\]/{print $3}' | sort -u | tr '\n' ' ')"

section "BASICS"
{
  echo "wifi_device: ${DEV}"
  echo "default_route_interface: ${DEFAULT_IF}"
  echo "gateway: ${GW}"
  echo "ip: ${IP}"
  echo "dns: ${DNS}"
} >> "${REPORT}"

if [ -z "${GW}" ]; then
  echo "NOT CONNECTED: no default route. Join a network, then run again." | tee -a "${REPORT}"
  echo "REPORT_PATH=${REPORT}"
  exit 2
fi

# ---------- Wi-Fi link and neighbours ----------
section "WIFI LINK AND NEARBY NETWORKS"
system_profiler SPAirPortDataType > "${TMP}/sp.txt" 2>&1
cat "${TMP}/sp.txt" >> "${REPORT}"

CUR="$(awk '/Current Network Information:/{f=1; next} /Other Local Wi-Fi Networks:|awdl0:|llw0:/{f=0} f' "${TMP}/sp.txt")"
OTH="$(awk '/Other Local Wi-Fi Networks:/{f=1; next} /awdl0:|llw0:/{f=0} f' "${TMP}/sp.txt")"
PHY="$(printf '%s\n' "${CUR}" | awk -F': ' '/PHY Mode/{print $2; exit}')"
CHAN_LINE="$(printf '%s\n' "${CUR}" | awk -F': ' '/Channel/{print $2; exit}')"
CH="${CHAN_LINE%% *}"
BAND="$(printf '%s' "${CHAN_LINE}" | sed -n -E 's/.*\(([0-9.]+GHz).*/\1/p')"
WIDTH="$(printf '%s' "${CHAN_LINE}" | sed -n -E 's/.*, ([0-9]+)MHz\).*/\1/p')"
SECURITY="$(printf '%s\n' "${CUR}" | awk -F': ' '/Security/{print $2; exit}')"
SIGNAL="$(printf '%s\n' "${CUR}" | awk -F': ' '/Signal/{print $2; exit}')"
RSSI="$(printf '%s' "${SIGNAL}" | awk '{print $1}')"
NOISE="$(printf '%s' "${SIGNAL}" | awk '{print $4}')"
SNR="$(awk -v r="${RSSI}" -v n="${NOISE}" 'BEGIN{if (r != "" && n != "") print r - n}')"
TX="$(printf '%s\n' "${CUR}" | awk -F': ' '/Transmit Rate/{print $2; exit}')"
MCS="$(printf '%s\n' "${CUR}" | awk -F': ' '/MCS Index/{print $2; exit}')"

# Other networks whose main channel falls on ours. 2.4 GHz channels overlap up to 4 numbers
# either side; on 5 and 6 GHz the reach grows with our width. An estimate, not a spectrum scan.
OVERLAP="$(printf '%s\n' "${OTH}" | awk -v ch="${CH}" -v band="${BAND}" -v width="${WIDTH}" '
  /Channel:/ {
    c = $2; b = $3; gsub(/[(,]/, "", b)
    if (b != band) next
    d = c - ch; if (d < 0) d = -d
    reach = (band == "2GHz") ? 4 : (width / 20 - 1) * 4
    if (d <= reach) n++
  }
  END { print n + 0 }')"

section "IPCONFIG SUMMARY"
ipconfig getsummary "${DEV}" >> "${REPORT}" 2>&1

section "INTERFACE ERRORS"
netstat -I "${DEV}" -b >> "${REPORT}" 2>&1

# ---------- sign-in page (hotel, cafe, airport) ----------
section "SIGN-IN PAGE CHECK"
CAPTIVE="unknown"
if curl -s -m 6 http://captive.apple.com/hotspot-detect.html 2>/dev/null | grep -q "Success"; then
  CAPTIVE="open"
else
  CAPTIVE="blocked"
fi
echo "internet_past_sign_in_page: ${CAPTIVE}" >> "${REPORT}"

# ---------- latency ----------
section "PING ROUTER x20"
ping -c 20 -i 0.2 "${GW}" > "${TMP}/ping_gw.txt" 2>&1
tail -3 "${TMP}/ping_gw.txt" >> "${REPORT}"
GW_MS="$(awk -F'/' '/round-trip/{print $5}' "${TMP}/ping_gw.txt")"
GW_LOSS="$(sed -n -E 's/.* ([0-9.]+)% packet loss.*/\1/p' "${TMP}/ping_gw.txt")"

section "PING INTERNET x20 (1.1.1.1)"
ping -c 20 -i 0.2 1.1.1.1 > "${TMP}/ping_net.txt" 2>&1
tail -3 "${TMP}/ping_net.txt" >> "${REPORT}"
NET_MS="$(awk -F'/' '/round-trip/{print $5}' "${TMP}/ping_net.txt")"
NET_LOSS="$(sed -n -E 's/.* ([0-9.]+)% packet loss.*/\1/p' "${TMP}/ping_net.txt")"

section "DNS LOOKUP TIME"
: > "${TMP}/dns.txt"
for host in apple.com google.com cloudflare.com; do
  T="$(dig +tries=1 +time=3 "${host}" 2>/dev/null | awk '/Query time:/{print $4}')"
  echo "${host}: ${T:-failed} ms" >> "${REPORT}"
  [ -n "${T}" ] && echo "${T}" >> "${TMP}/dns.txt"
done
# Middle value of the three, so one uncached lookup does not skew the number; slowest shown beside it.
DNS_MS="$(sort -n "${TMP}/dns.txt" | awk '{a[NR] = $1} END{if (NR) print a[int((NR + 1) / 2)]}')"
DNS_MAX="$(sort -n "${TMP}/dns.txt" | tail -1)"

# ---------- speed ----------
section "SPEED TEST"
DOWN=""; UP=""; RPM=""; RPM_WORD=""; IDLE_MS=""
if [ "${SPEED}" -eq 0 ]; then
  echo "skipped (--no-speed)" >> "${REPORT}"
elif ! command -v networkQuality > /dev/null 2>&1; then
  echo "networkQuality not found (needs macOS 12 or newer)" >> "${REPORT}"
else
  networkQuality -v > "${TMP}/nq.txt" 2>&1
  cat "${TMP}/nq.txt" >> "${REPORT}"
  DOWN="$(awk -F': ' '/^Downlink capacity:/{print $2; exit}' "${TMP}/nq.txt")"
  UP="$(awk -F': ' '/^Uplink capacity:/{print $2; exit}' "${TMP}/nq.txt")"
  RPM="$(sed -n -E 's/^Responsiveness: .*\| ([0-9]+) RPM.*/\1/p' "${TMP}/nq.txt")"
  RPM_WORD="$(sed -n -E 's/^Responsiveness: ([A-Za-z]+) .*/\1/p' "${TMP}/nq.txt")"
  IDLE_MS="$(sed -n -E 's/^Idle Latency: ([0-9.]+) milliseconds.*/\1/p' "${TMP}/nq.txt")"
fi

# ---------- flags ----------
FLAGS=()
if [ -n "${DEFAULT_IF}" ] && [ "${DEFAULT_IF}" != "${DEV}" ]; then
  FLAGS+=("NOT-WIFI: traffic leaves through ${DEFAULT_IF}, not Wi-Fi (${DEV}). A VPN or a cable is in use, so the speed numbers are for that path.")
fi
[ "${CAPTIVE}" = "blocked" ] && FLAGS+=("SIGN-IN: the network's sign-in page has not been passed (or the internet is down). Sign in, then run again.")
[ "${GW}" = "172.20.10.1" ] && FLAGS+=("HOTSPOT: this is an iPhone hotspot. Speed is the phone's mobile signal; no router to tune.")
[ "${BAND}" = "2GHz" ] && FLAGS+=("BAND: on 2.4 GHz, the slow and crowded band. Join the 5 GHz name if the network has one.")
less_than "${RSSI}" -67 && FLAGS+=("SIGNAL: weak signal (${RSSI} dBm, want -67 or better). Move closer or use a nearer access point.")
less_than "${SNR}" 25 && FLAGS+=("NOISE: signal is only ${SNR} dB above the noise (want 25 or more).")
if more_than "${OVERLAP}" 0; then
  FLAGS+=("CHANNEL: ${OVERLAP} other network(s) overlap channel ${CH} (${BAND}, ${WIDTH} MHz).")
  [ "${WIDTH}" = "160" ] && FLAGS+=("WIDTH: 160 MHz with neighbours on it. 80 MHz usually holds a higher, steadier rate.")
fi
if [ "${BAND}" = "2GHz" ] && more_than "${WIDTH}" 20; then
  FLAGS+=("WIDTH: ${WIDTH} MHz on 2.4 GHz collides with neighbours. 20 MHz is the right width there.")
fi
if more_than "${GW_LOSS}" 0 || more_than "${GW_MS}" 10; then
  FLAGS+=("WIFI-HOP: the hop to the router is slow or losing packets (${GW_MS} ms, ${GW_LOSS}% loss). The problem is the Wi-Fi, not the internet line.")
elif more_than "${NET_LOSS}" 0; then
  FLAGS+=("LINE: packets are lost beyond the router (${NET_LOSS}%) while the Wi-Fi hop is clean. The internet line or provider is the problem.")
fi
case "${RPM_WORD}" in
  Low|Medium) FLAGS+=("LOAD: delay grows when the line is busy (${RPM} RPM, rated ${RPM_WORD}). Router queue setting (QoS / SQM) or the line itself.") ;;
esac
more_than "${DNS_MS}" 100 && FLAGS+=("DNS: name lookups are slow (${DNS_MS} ms typical). The network's DNS server is slow; another DNS on the Mac is the fix.")
case "${SECURITY}" in
  *None*|*Open*|*WEP*) FLAGS+=("SECURITY: ${SECURITY}. Treat it as a public network.") ;;
esac

# ---------- summary ----------
section "SUMMARY"
{
  echo "label: ${LABEL}"
  echo "gateway: ${GW}"
  echo "band: ${BAND:-unknown}   channel: ${CH:-unknown}   width: ${WIDTH:-unknown} MHz   mode: ${PHY:-unknown}"
  echo "signal: ${RSSI:-?} dBm   noise: ${NOISE:-?} dBm   above noise: ${SNR:-?} dB"
  echo "link rate: ${TX:-?} Mbps   MCS: ${MCS:-?}   security: ${SECURITY:-?}"
  echo "overlapping networks (estimate): ${OVERLAP}"
  echo "ping router: ${GW_MS:-?} ms, ${GW_LOSS:-?}% loss   ping internet: ${NET_MS:-?} ms, ${NET_LOSS:-?}% loss"
  echo "dns lookup: ${DNS_MS:-?} ms typical, ${DNS_MAX:-?} ms slowest of 3"
  echo "download: ${DOWN:-not measured}   upload: ${UP:-not measured}"
  echo "idle delay: ${IDLE_MS:-?} ms   under load: ${RPM:-?} RPM ${RPM_WORD}"
  echo "flags: ${#FLAGS[@]}"
  for f in "${FLAGS[@]}"; do echo "  - ${f}"; done
} > "${TMP}/summary.txt"
cat "${TMP}/summary.txt" >> "${REPORT}"

if [ ! -f "${HISTORY}" ]; then
  echo "time,label,gateway,band,channel,width_mhz,mode,rssi_dbm,noise_dbm,link_rate_mbps,mcs,overlap,ping_router_ms,ping_internet_ms,download,upload,rpm,idle_ms" > "${HISTORY}"
fi
echo "${STAMP},${LABEL},${GW},${BAND},${CH},${WIDTH},${PHY},${RSSI},${NOISE},${TX},${MCS},${OVERLAP},${GW_MS},${NET_MS},${DOWN},${UP},${RPM},${IDLE_MS}" >> "${HISTORY}"

cat "${TMP}/summary.txt"
echo "HISTORY_PATH=${HISTORY}"
echo "REPORT_PATH=${REPORT}"
