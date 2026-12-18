# Reading the report

## Is it the Wi-Fi or the line?

- Link rate (Mbps) is the radio speed between Mac and router. Real throughput is roughly half of it. If half the link rate is well above the measured download, the Wi-Fi is not the cap: the plan, the line or the router's internet side is.
- Download and upload nearly equal, and steady between runs, usually means a plan limit (fibre plans are often symmetric).
- Ping to the router shows the Wi-Fi hop alone (good: under 5 ms, 0% loss). Ping to 1.1.1.1 adds the line.
- One speed test is one sample. Before calling a change better or worse, look for a difference above about 10%, and repeat the test when it is close.

## Flags and what to do

| Flag | Cause | Router the user manages | Someone else's network |
|---|---|---|---|
| `BAND` | Joined the 2.4 GHz name | Give 5 GHz its own name or turn on band steering | Join the 5 GHz name if listed |
| `SIGNAL` | Too far, walls | Move the router higher and central; add an access point | Sit closer to the access point |
| `NOISE` | Interference near the Mac or router | Move away from microwaves, USB 3 hubs, baby monitors; change channel | Move seats |
| `CHANNEL` | Neighbours on the same channel | Change to the emptiest channel seen in the scan (5 GHz: 36, 52, 100, 149 blocks; 2.4 GHz: only 1, 6 or 11) | Nothing to change; try the other band |
| `WIDTH` (160 MHz) | Wide channel picks up more neighbours and noise | Set 80 MHz, retest; keep whichever measures faster | Nothing |
| `WIDTH` (2.4 GHz above 20) | 40 MHz covers most of the band | Set 20 MHz | Nothing |
| `WIFI-HOP` | Loss or delay before the router | Fix channel, width, signal first; then router firmware and a reboot | Move, or use a hotspot |
| `LINE` | Loss after the router | Call the provider with the ping numbers; check the modem's cable or fibre light | Nothing; use a hotspot |
| `LOAD` | Router queues packets when the line is full | Turn on QoS / SQM / "smart queue" and set it to about 90% of measured down and up | Pause other downloads; nothing else |
| `HOTSPOT` | Phone's mobile signal | Move the phone to a window; on iPhone try "Maximize Compatibility" off (5 GHz) | same |
| `DNS` | The network's DNS server answers slowly | Set a faster DNS in the router's internet settings (old and new value first) | Set DNS on the Mac for this network (see below) |
| `SIGN-IN` | Sign-in page not passed | n.a. | The user signs in, then run again |
| `NOT-WIFI` | VPN or cable carries the traffic | Test with the VPN off to see the Wi-Fi itself | same |
| `SECURITY` | Open or WEP network | Set WPA2 or WPA3 | Treat as public: no banking without a VPN |

No flags and still slow: compare the download with the plan speed, test with a cable into the router if possible, and look at the slowest DNS lookup in the summary. One slow lookup out of three is usually a name the router had not cached; if it stays above about 500 ms on a second run, treat it like the `DNS` flag.

## Mac-side changes (allowed on any network, still one at a time with a yes)

- Join the other band's network name.
- DNS servers for this network: System Settings → Wi-Fi → Details → DNS. Note the old list before changing.
- Turn the VPN off for the test.
- Forget and rejoin the network after a router change that the Mac did not pick up.

## Router admin notes

- The admin page is at the gateway address the script prints. The page's title and login form usually name the brand.
- Backup is usually under System, Administration or Maintenance: "Backup", "Export config" or "Save settings". The download is a file the user should keep; say its name and where it was saved.
- Wi-Fi changes restart the radio: the Mac drops for 10 to 60 seconds. Wait for it to rejoin before testing.
- 5 GHz channels 52 to 144 (DFS) can make the router pause for a minute to listen for radar and may move by themselves. Say this in the risk column when proposing one.
- Leave these alone unless the user asks: admin password, Wi-Fi name and password, firmware updates, factory reset, port forwarding, remote management.

## Networks seen

Keep a short log of networks you diagnose here (gateway address, date, measured speeds, channel and width, delay rating, what you changed). Leave it empty in a shared copy.
