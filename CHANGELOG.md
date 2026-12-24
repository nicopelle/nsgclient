# Changelog

## v26.12.1 (RPM release 5) — 2026-12-24

- Fixed: upgrading or removing the RPM with the VPN connected stopped the
  helper service before it could remove the tunnel rules. The leftover nft rule
  kept sending DNS queries into the closed tunnel: *Could not resolve host*.

## v26.12.1 (RPM release 4) — 2026-12-24

- New menu launcher `/usr/libexec/nsgclient-launch`: a client left hanging
  without a VPN tunnel is replaced instead of blocking the new start. With the
  tunnel up nothing is stopped. New menu action *Restart client*.
- README: `git` added to the build prerequisites, RHEL 10 build command,
  broken table of the environment variables fixed.
- Known issue documented: after a disconnect the client may stay alive in the
  background and not show the login window again (also with the official
  Ubuntu package).
- `extras/nsgclient-start.sh`: clean restart of the client.
- README: on RHEL 10 the systemd-resolved service is optional. The client
  intercepts DNS queries by itself, so the NetworkManager default works too
  (tested on a second RHEL 10.3 machine). Section 7.1 b now describes both
  setups and the half-way states that break name resolution. The RPM is unchanged.

## v26.12.1 (RPM release 3) — 2026-12-21

- Built and tested on RHEL 10.3 (`DIST=.el10`), upgrade from release 2 verified,
  VPN working after reboot with the packaged rp_filter setting.
- `%description` mentions RHEL 10.x and that one RPM serves both distributions.
- `/usr/local/bin/NSGClient` is a relative symlink (no "absolute symlink" warning).
- Build script: `DIST=` (empty) builds without a release suffix; on Ubuntu, RPM
  queries use a private rpm database (no more "can't create keyring lock" errors).

## v26.12.1 (RPM release 2) — 2026-12-20

- RPM release 2: `/usr/lib/sysctl.d/60-nsgclient-rp_filter.conf` sets loose
  reverse path filtering (`rp_filter = 2`). With the RHEL 10 default strict
  mode the kernel dropped every reply arriving on `Citrix_VA`.
- RHEL 10.3 tested: VPN, corporate DNS and SSH work. One RPM for Fedora 45 and RHEL 10.
- README: rp_filter section, more troubleshooting entries.

## v26.12.1 — 2026-12-20

- First release of the recipe, tested with `nsginstaller64.deb` 26.12.1 on Fedora 45.
- RPM spec: payload of the `.deb` unchanged, systemd units in `/usr/lib/systemd/system`,
  `cap_net_raw` via `%caps`, CA certificate via `update-ca-trust`,
  polkit rule for the DNS cache flush (group `wheel`).
- Library dependencies from the ELF sonames; private Citrix libraries and the
  Debian-only `CURL_OPENSSL_4` symbol tag excluded.
- Build script runs on Fedora and on Ubuntu/Debian, optional RPM signing.
- README: RHEL 10.3 support (EPEL 10 + CRB) and DNS setup with systemd-resolved
  before installing (without it RHEL loses name resolution).
