LazyCat microserver package __VERSION__ based on upstream __UPSTREAM__.

- Private Avahi + D-Bus run inside the container; mDNS auto-discovery of Apple TVs on the same LAN (ZEROCONF enabled)
- Manual IP entry, existing data directory, sideloading and re-signing all preserved
- Upstream application source is unmodified; customization is the in-container mDNS runtime only (see packaging/)
- CI verified: D-Bus socket, Avahi startup, homepage and /api/scan/wireless endpoint

If multicast is blocked or AP isolation is enabled, discovery may return nothing; use manual IP entry instead.