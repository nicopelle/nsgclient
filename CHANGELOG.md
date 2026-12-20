# Changelog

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
