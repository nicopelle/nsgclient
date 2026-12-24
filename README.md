# nsgclient — Citrix Secure Access client for Fedora and RHEL 10 (RPM build recipe)

Build an RPM of the **Citrix Secure Access** (NetScaler Gateway) VPN client for
**Fedora** and **Red Hat Enterprise Linux 10** (one RPM for both) from the official Debian package `nsginstaller64.deb` published by Citrix.

This repository contains **only the build recipe** (an RPM spec file and a
build script). It does **not** contain, and will never distribute, any Citrix
software: you download `nsginstaller64.deb` yourself from Citrix and build the
RPM on your own machine.

> **Unofficial project.** Not affiliated with, endorsed by or supported by
> Cloud Software Group, Inc. or Citrix Systems, Inc. Citrix officially supports
> the Linux client on Ubuntu only. Use at your own risk.

---

## Table of contents

1. [Status and tested versions](#1-status-and-tested-versions)
2. [How it works](#2-how-it-works)
3. [Prerequisites for building](#3-prerequisites-for-building)
4. [Getting nsginstaller64.deb](#4-getting-nsginstaller64deb)
5. [Building the RPM](#5-building-the-rpm)
6. [Signing the RPM (optional)](#6-signing-the-rpm-optional)
7. [Installing on Fedora and RHEL 10](#7-installing-on-fedora-and-rhel-10) — RHEL 10: [section 7.1](#71-rhel-10-and-rebuilds-almalinux-rocky-linux)
8. [Post-install checks and first connection](#8-post-install-checks-and-first-connection)
9. [Dependency mapping Ubuntu → Fedora](#9-dependency-mapping-ubuntu--fedora)
10. [Differences from the Debian package](#10-differences-from-the-debian-package)
11. [Files installed](#11-files-installed)
12. [Upgrade and uninstall](#12-upgrade-and-uninstall)
13. [Known limitations](#13-known-limitations)
14. [Troubleshooting](#14-troubleshooting)
15. [Repository layout](#15-repository-layout)
16. [Legal notes](#16-legal-notes)
17. [License](#17-license)

---

## 1. Status and tested versions

| Component | Version | Result |
|---|---|---|
| `nsginstaller64.deb` (nsgclient) | 26.12.1 | builds and works |
| Target system | Fedora 45, x86_64 | installs with `dnf`, VPN works |
| Build host | Ubuntu 24.04 (`rpm` package, rpmbuild 4.18) | OK |
| Build host | Fedora 45 (`rpm-build`) | expected to work, not yet tested |
| Build host | RHEL 10.3 (`rpm-build` 4.19, `DIST=.el10`) | OK; upgrade 2.fc45 → 3.el10 with `dnf upgrade` OK |
| Target system | RHEL 10.3, x86_64, with EPEL 10 + CRB | installs with `dnf` (same RPM, release 2 or later), VPN works (DNS, SSH to corporate hosts) with both DNS setups of section 7.1 b |

SHA256 of the tested `.deb`:

```
3d1889c419912d5aac9a76826b7a5e8cd52ae008a803e218e7531a745cfec8e2  nsginstaller64.deb  (26.12.1, 9092374 bytes)
```

Other client versions will most likely build too (the version is read from the
`.deb` itself), but only the versions in the table above have been tested.
Reports for other versions are welcome (see issues).

Architecture: **x86_64 only** (Citrix publishes only an amd64 package).

---

## 2. How it works

1. The `.deb` is unpacked with `ar` and `tar` (no `dpkg` needed).
2. The payload (`/opt/Citrix/NSGClient`, `/opt/Citrix/EPA`, systemd units,
   autostart entry) is copied **unmodified**: no Citrix binary is patched.
3. Debian-specific paths and post-install steps are translated to their
   Fedora equivalents (systemd unit directory, CA trust store, polkit group,
   file capabilities set by rpm, ...).
4. Library dependencies are **not** copied from the Debian `control` file:
   rpm's automatic dependency generator reads the ELF sonames actually needed
   by the Citrix binaries (`libssl.so.3`, `libwebkit2gtk-4.1.so.0`, ...), and
   `dnf` resolves them against the Fedora repositories. This is why the same
   spec keeps working when Fedora renames or splits packages.
5. Command-line tools the binaries call at run time (`/usr/sbin/nft`,
   `/usr/sbin/ip`, `/usr/bin/resolvectl`, `xdg-open`, ...) are declared as
   explicit `Requires`.

---

## 3. Prerequisites for building

You can build on **Fedora**, **RHEL 10** or **Ubuntu/Debian**. Root is not needed for
the build, only for installing the build tools.

### On Fedora (recommended)

```bash
sudo dnf install git rpm-build binutils tar
# optional, only to sign the RPM:
sudo dnf install rpm-sign gnupg2
```

| Package | Why |
|---|---|
| `git` | to clone this repository |
| `rpm-build` | `rpmbuild` and the automatic ELF dependency generator |
| `binutils` | `ar`, to unpack the `.deb` |
| `tar` | to unpack `data.tar.*` / `control.tar.*` |
| `rpm-sign`, `gnupg2` | optional, `rpmsign` + GPG key |

### On RHEL 10

```bash
sudo dnf install git rpm-build binutils tar
# optional, only to sign the RPM:
sudo dnf install rpm-sign gnupg2
```

All these packages are in the RHEL BaseOS/AppStream repositories: building
needs neither CRB nor EPEL (those are needed only to **install** the RPM, see
section 7.1). Use `DIST=.el10` for an `.el10` file name.

### On Ubuntu / Debian

```bash
sudo apt-get install git rpm binutils
```

The Debian/Ubuntu `rpm` package ships `rpmbuild`, `rpmsign` and the
dependency generators. The build script detects a non-rpm host and:

- passes `--nodeps` to `rpmbuild` (the local rpm database is empty, so
  BuildRequires cannot be checked; this does **not** affect the runtime
  Requires of the resulting RPM);
- sets the release suffix to `.fc45` (override with `DIST=`).

The resulting RPM is identical in content and dependencies to one built on
Fedora. Do **not** install it on Ubuntu with `rpm -i`.

---

## 4. Getting nsginstaller64.deb

1. Go to the Citrix download page:
   <https://www.citrix.com/downloads/citrix-secure-access/plug-ins/citrix-secure-access-client-for-linux.html>
2. Download **Citrix Secure Access client for Ubuntu** (64-bit) —
   the file is `nsginstaller64.deb`. You must accept the Citrix license there.
3. Optionally verify the checksum against the table in section 1:

```bash
sha256sum nsginstaller64.deb
```

The EPA client (`nsepa`) is a separate package and is **not** covered by this
recipe.

---

## 5. Building the RPM

### With the build script (recommended)

```bash
git clone https://github.com/nicopelle/nsgclient.git
cd nsgclient
./build_nsgclient_rpm.sh ~/Downloads/nsginstaller64.deb              # Fedora, Ubuntu
DIST=.el10 ./build_nsgclient_rpm.sh ~/Downloads/nsginstaller64.deb   # RHEL 10
```

The script:

1. checks the tools (`rpmbuild`, `rpm`, `ar`, `tar`);
2. reads `Package`, `Version` and `Architecture` from the `.deb` and refuses
   anything that is not `nsgclient` / `amd64`;
3. prepares a private rpmbuild tree (default `~/rpmbuild-nsgclient`);
4. runs `rpmbuild -bb` with `nsg_version` = the `.deb` version, so the RPM is
   always versioned like the `.deb` (e.g. `nsgclient-26.12.1-5.fc45.x86_64.rpm`);
5. optionally signs the RPM;
6. prints the RPM path, its Requires and the file capabilities.

Environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `WORKDIR` | `~/rpmbuild-nsgclient` | rpmbuild `_topdir` |
| `DIST` | system `%{dist}` on Fedora, `.fc45` elsewhere | release suffix: `DIST=.el10` for RHEL 10, `DIST=.fc46`, or `DIST=` (empty) for no suffix |
| `RPM_SIGN_KEY` | unset | GPG key id/uid used by `rpmsign` |

The release suffix is only a label for the build target: the content and the
dependencies of the RPM are the same, and one RPM installs on both Fedora 45
and RHEL 10. Outside Fedora (RHEL and Ubuntu) the default is `.fc45`, even
though the RPM was not built on Fedora: on RHEL 10 pass `DIST=.el10`.

Example:

```bash
WORKDIR=/tmp/nsgbuild DIST=.fc45 ./build_nsgclient_rpm.sh ./nsginstaller64.deb ./nsgclient.spec
```

Output: `$WORKDIR/RPMS/x86_64/nsgclient-<version>-<release><dist>.x86_64.rpm`

### Manually with rpmbuild

```bash
mkdir -p ~/rpmbuild/{SOURCES,SPECS}
cp nsginstaller64.deb ~/rpmbuild/SOURCES/
cp nsgclient.spec     ~/rpmbuild/SPECS/
rpmbuild -bb --define "nsg_version 26.12.1" ~/rpmbuild/SPECS/nsgclient.spec
# on Ubuntu add:  --nodeps --define "dist .fc45"
```

`nsg_version` **must** match the `Version:` of the `.deb`; `%prep` checks it
and stops otherwise.

### Inspecting the result

```bash
rpm -qpi  nsgclient-*.rpm            # metadata
rpm -qpR  nsgclient-*.rpm            # dependencies
rpm -qpl  nsgclient-*.rpm            # files
rpm -qp --scripts  nsgclient-*.rpm   # scriptlets
rpm -qp --filecaps nsgclient-*.rpm   # NSGClient must show cap_net_raw=eip
```

---

## 6. Signing the RPM (optional)

Since Fedora 45, `rpm -i` refuses packages whose signature cannot be verified
(`%_pkgverify_level` = `all`). `dnf install ./file.rpm` still installs unsigned
local packages with a warning, so signing is optional — but recommended if you
publish the RPM in a private repository for your team.

```bash
# one-off: create a signing key
gpg --quick-generate-key "Your Name <you@example.com>" rsa4096 sign 2y

# build and sign
RPM_SIGN_KEY="you@example.com" ./build_nsgclient_rpm.sh ./nsginstaller64.deb

# on every Fedora machine that installs it
gpg --armor --export you@example.com > RPM-GPG-KEY-nsgclient
sudo rpmkeys --import RPM-GPG-KEY-nsgclient
rpmkeys -K nsgclient-*.rpm          # must say: digests signatures OK
```

---

## 7. Installing on Fedora and RHEL 10

```bash
sudo dnf install ./nsgclient-26.12.1-5.fc45.x86_64.rpm
```

Use `dnf`, **not** `rpm -i`: `dnf` resolves all the dependencies (about 60
sonames, including the OpenSSL 3 compatibility library `openssl3-libs`) and
accepts unsigned local packages.

What happens during installation:

- `nsgverctl.service` (the root helper of the client) is enabled and started;
- `csa-alwayson-setup.service` is enabled (it does nothing unless
  `/etc/citrix/alwayson.conf` exists);
- NetworkManager is reloaded to pick up `citrix_va.conf` (the `Citrix_VA*`
  tunnel devices are left unmanaged);
- the CA trust store is regenerated with `update-ca-trust`.

---

### 7.1 RHEL 10 (and rebuilds: AlmaLinux, Rocky Linux)

The same RPM installs on RHEL 10.3, but the system needs some preparation
that Fedora does not. Do the steps **in this order**:

| # | Step | Where |
|---|---|---|
| 0 | system registered with Red Hat (`sudo subscription-manager status` → *Overall Status: Registered*) | — |
| 1 | enable the **CodeReady Linux Builder** repository (`codeready-builder-for-rhel-10-x86_64-rpms`) | a) |
| 2 | install **EPEL 10** (`epel-release`) | a) |
| 3 | choose the **DNS setup**: A (NetworkManager default, nothing to do before installing) or B (systemd-resolved, to be configured now) | b) |
| 4 | install the RPM with `dnf` (release 2 or later: sets `rp_filter = 2` by itself) | c) |
| 5 | setup A only: check that DNS still works; then post-install checks, tray icon, first connection | b), section 8 |


**a) Five libraries come from EPEL 10**, which needs the CodeReady Builder
(CRB) repository, so CRB must be enabled **first**: `webkit2gtk4.1`, `javascriptcoregtk4.1`,
`libayatana-appindicator-gtk3`, `pugixml`, `libXScrnSaver`. Without EPEL,
`dnf` stops with *nothing provides libwebkit2gtk-4.1.so.0()(64bit)* and four
similar lines.

```bash
sudo subscription-manager repos --enable codeready-builder-for-rhel-10-$(arch)-rpms
#   (AlmaLinux/Rocky: sudo dnf config-manager --set-enabled crb)
sudo dnf install https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm
sudo dnf makecache
dnf repolist | grep -Ei 'codeready|epel'    # both must be listed
```

Installing `epel-release` may pull in `selinux-policy-targeted-extra` from
CRB; on RHEL 10.3 its `%posttrans` scriptlet can fail with *exit status 255*.
It does not affect nsgclient, but rebuild and reload the policy before going
on, and check that SELinux is still enforcing:

```bash
sudo semodule -B && echo POLICY_OK
getenforce                                  # Enforcing
```

**b) DNS: two working setups, do not mix them.** On RHEL, NetworkManager
writes `/etc/resolv.conf` itself and `systemd-resolved` is not installed. The
RPM pulls the package in because the client calls `resolvectl`, but the
*service* is not needed to resolve corporate names. The client marks every
outgoing DNS packet, whatever server it is addressed to, sends it through the
tunnel and answers with its own DNS proxy (addresses in `100.64.x.x`). With
the VPN connected you can see the rule:

```bash
sudo nft list ruleset | grep 'dport 53'
# meta l4proto { tcp, udp } th dport 53 meta mark != 0xc5a00002 meta mark set 0xc5a00001
```

Both setups have been tested on RHEL 10.3, on two different machines:

| | A: NetworkManager default | B: systemd-resolved |
|---|---|---|
| `systemd-resolved` service | disabled, not running | enabled, running |
| `/etc/resolv.conf` | written by NetworkManager | link to `../run/systemd/resolve/stub-resolv.conf` |
| NetworkManager `dns=` setting | not set | `dns=systemd-resolved` |
| Work to do | one check after installing | configuration before installing |

Choose **A** unless you already use systemd-resolved or want it for other
reasons. What breaks name resolution is a **half-way state**, for example:

- `dns=systemd-resolved` set in NetworkManager while `/etc/resolv.conf` is not
  the link to the stub: the file contains only `# Generated by NetworkManager`
  and no nameserver, so nothing is resolved, with or without the VPN;
- `/etc/resolv.conf` linked to the stub while the service is not running.

**Setup A: keep the NetworkManager default.** Install the client (see the end
of this section), then check:

```bash
systemctl is-enabled systemd-resolved       # disabled
readlink /etc/resolv.conf                   # nothing, or /run/NetworkManager/resolv.conf
getent hosts www.redhat.com && echo DNS_OK
```

If `/etc/resolv.conf` has become a link to `systemd/resolve/stub-resolv.conf`
(the `systemd-resolved` package can create it when it is installed), give it
back to NetworkManager:

```bash
sudo ln -sf /run/NetworkManager/resolv.conf /etc/resolv.conf
sudo systemctl restart NetworkManager
getent hosts www.redhat.com && echo DNS_OK
```

**Setup B: systemd-resolved.** Configure it **before** installing nsgclient,
and verify it while the machine is still online:

```bash
# 1. resolved alone, from the RHEL BaseOS repository
sudo dnf install -y systemd-resolved
sudo systemctl enable --now systemd-resolved

# 2. NetworkManager hands DNS over to resolved
printf '[main]\ndns=systemd-resolved\n' | sudo tee /etc/NetworkManager/conf.d/90-resolved.conf

# 3. /etc/resolv.conf -> resolved stub (ln -sf replaces the file, nothing is deleted by hand)
sudo ln -sf ../run/systemd/resolve/stub-resolv.conf /etc/resolv.conf

# 4. restart NetworkManager and re-activate the active connection,
#    so the DHCP DNS servers are pushed to resolved
sudo systemctl restart NetworkManager
sleep 5
CONN=$(nmcli -g NAME connection show --active | head -n 1)
sudo nmcli connection up "$CONN"

# 5. checks: all four must pass before going on
ls -l /etc/resolv.conf                       # -> ../run/systemd/resolve/stub-resolv.conf
resolvectl status | grep -E 'resolv.conf mode|DNS Servers|Default Route'
                                             # mode: stub, a DNS server, Default Route: yes
getent hosts www.redhat.com && echo DNS_OK
```

If step 5 fails, go back to the RHEL default (setup A) without losing
connectivity:

```bash
sudo mv /etc/NetworkManager/conf.d/90-resolved.conf /etc/NetworkManager/conf.d/90-resolved.conf.off
sudo systemctl disable --now systemd-resolved
sudo ln -sf /run/NetworkManager/resolv.conf /etc/resolv.conf
sudo systemctl restart NetworkManager
```

**c) Strict reverse path filtering (handled by the RPM from release 2).**
RHEL sets `net.ipv4.conf.default.rp_filter = 1` (strict). The client routes
tunnel traffic by firewall mark (`ip rule ... fwmark 0xc5a00001 lookup csa`),
so for the kernel the "expected" interface of a corporate address is still
the Wi-Fi/Ethernet one, and every reply arriving on `Citrix_VA` is dropped:
the VPN shows *Connected*, but no corporate host answers and name resolution
through the tunnel hangs. The counter `TcpExtIPReversePathFilter` grows at
each attempt:

```bash
nstat -az TcpExtIPReversePathFilter
```

Release 2 of the RPM ships `/usr/lib/sysctl.d/60-nsgclient-rp_filter.conf`,
which sets loose mode (`2`, the Ubuntu and Fedora default) for `all` and
`default`, and applies it at install time. Loose mode still drops packets
from addresses that are not routable at all. To apply it by hand on an older
build:

```bash
sudo sysctl -w net.ipv4.conf.all.rp_filter=2 net.ipv4.conf.default.rp_filter=2
```

Now install the client (with setup B, only after `DNS_OK` has been printed):

```bash
sudo dnf install ./nsgclient-26.12.1-5.fc45.x86_64.rpm
```

On RHEL you may rebuild with `DIST=.el10` for a cleaner file name; the
content and dependencies are the same.

## 8. Post-install checks and first connection

```bash
# 1. root helper running
systemctl is-active nsgverctl            # -> active

# 2. capability on the client binary
getcap /opt/Citrix/NSGClient/bin/NSGClient   # -> cap_net_raw=eip

# 3. your user must be in group wheel for the DNS-flush polkit rule
id -nG | tr ' ' '\n' | grep -x wheel

# 4. no missing libraries
ldd /opt/Citrix/NSGClient/bin/NSGClient     | grep 'not found' || echo OK
ldd /opt/Citrix/NSGClient/service/nsgverctl | grep 'not found' || echo OK
```

**Tray icon (GNOME).** Fedora's GNOME has no system tray by default. The RPM
pulls in `gnome-shell-extension-appindicator` as a weak dependency when
`gnome-shell` is installed. After installing the RPM log out and back in, so
that GNOME finds the extension, then enable it once:

```bash
gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com
```

KDE Plasma and most other desktops show the icon without extra steps.

**First connection.** Open your gateway URL in the browser (Chrome, Firefox or
Edge), log in, and when the browser asks to open the `citrixsso` link, allow it:
the handler is registered by `/usr/share/applications/nsgclient.desktop`.
Alternatively start the client from the application menu, where Citrix named
the entry **Citrix SecurAccess**, or from a terminal:

```bash
/opt/Citrix/NSGClient/bin/NSGClient
```

---

## 9. Dependency mapping Ubuntu → Fedora

Dependencies that the Ubuntu setup needed, and how they are covered on Fedora 45.

| Ubuntu 26.10 | Fedora 45 | How |
|---|---|---|
| `libssl3t64` (OpenSSL 3 next to OpenSSL 4) | `openssl3-libs` | auto, `libssl.so.3` / `libcrypto.so.3` (Fedora 45 ships OpenSSL 4 as default and OpenSSL 3 as compat package) |
| `libwebkit2gtk-4.1-0` | `webkit2gtk4.1`, `javascriptcoregtk4.1` | auto |
| `libayatana-appindicator3-1` | `libayatana-appindicator-gtk3` | auto |
| `libnm0` | `NetworkManager-libnm` | auto |
| `libnl-3-200`, `libnl-route-3-200` | `libnl3` | auto |
| `libnl-cli-3-200`, `libnl-genl-3-200` | — | **not needed**: listed in the Debian control file, but no binary links or dlopens them |
| `libpugixml1v5` | `pugixml` | auto |
| `libnotify4` | `libnotify` | auto |
| `libxss1` | `libXScrnSaver` | auto |
| `libcurl4` | `libcurl` | auto (versioned tag `CURL_OPENSSL_4` filtered, see below) |
| `libarchive13` | `libarchive` | auto |
| `libsystemd0` | `systemd-libs` | auto |
| `libproxy1v5` | `libproxy` | auto |
| `zlib1g`, `libuuid1`, `libpam0g` | `zlib-ng-compat`, `libuuid`, `pam-libs` | auto |
| `iproute2` | `iproute` | explicit (`/usr/sbin/ip`) |
| `iptables` | `nftables` | explicit: the binaries call `/usr/sbin/nft`, never iptables |
| `resolvconf` | `systemd-resolved` | explicit: the binaries call `/usr/bin/resolvectl`; on RHEL the service may stay disabled (section 7.1 b) |
| `network-manager` | `NetworkManager` | explicit |
| `gnupg`, `libgpgme11`/`libgpgme45` | `gnupg2`, `gpgme` | Recommends (dlopened only for client autoupgrade) |
| `xdg-utils`, `python3`, `procps`, `util-linux` | same names (`procps-ng`) | explicit |
| polkit rule, group `sudo` | polkit rule, group `wheel` | shipped in the RPM |
| `ubuntu-appindicators@ubuntu.com` | `gnome-shell-extension-appindicator` | Recommends (only if `gnome-shell` is installed) |

**Why `CURL_OPENSSL_4` is filtered.** Debian builds libcurl with versioned
symbols (`curl_easy_init@CURL_OPENSSL_4`). Fedora's libcurl has no symbol
versioning: the dynamic loader accepts unversioned libraries for versioned
references, so the binary runs, but the auto-generated
`libcurl.so.4(CURL_OPENSSL_4)(64bit)` requirement would be unsatisfiable for
`dnf`. The spec drops only that versioned requirement; `libcurl.so.4()(64bit)`
stays.

**Private libraries.** `libcsawebui.so`, `libsentry.so`,
`libAnalyticsInterface.so` and `libepalib.so` live in `/opt/Citrix` and are
loaded via RUNPATH/dlopen. They are excluded from Provides and Requires so
they never satisfy or demand anything system-wide.

**Two OpenSSL versions in one process.** `NSGClient` links OpenSSL 3 directly,
while Fedora's libcurl links OpenSSL 4. Both coexist thanks to symbol
versioning (`OPENSSL_3.0.0` vs `OPENSSL_4.0.0`) — the same situation as on
Ubuntu 26.10.

---

## 10. Differences from the Debian package

| Debian `postinst`/`prerm` | This RPM |
|---|---|
| units in `/lib/systemd/system` | `/usr/lib/systemd/system` |
| `setcap cap_net_raw+eip` in postinst | `%caps(cap_net_raw=eip)`: set by rpm, verified by `rpm -V` |
| copy cert to `/usr/local/share/ca-certificates` + `update-ca-certificates` | `/usr/share/pki/ca-trust-source/anchors/` + `update-ca-trust` |
| copy `citrix_va.conf`, `rt_csa.conf`, `.desktop`, symlink at install time | files owned by the package (`%config(noreplace)` where applicable) |
| `mv globalConfiguration.json → .old` in preinst, merge in postinst | copy in `%pre`, same Citrix merge script (`python3 -I`) in `%post`: your settings survive upgrades |
| runtime files deleted with `rm` in postrm | declared `%ghost`: rpm removes them on uninstall |
| `pam-auth-update` profile `/usr/share/pam-configs/csa-alwayson` | not shipped (Debian-only, see limitations) |
| menu entry starts `NSGClient` directly | menu entry starts `/usr/libexec/nsgclient-launch`, which replaces a hung instance (section 13) |
| (relies on the Ubuntu loose `rp_filter` default) | `/usr/lib/sysctl.d/60-nsgclient-rp_filter.conf` sets `rp_filter = 2` explicitly |
| `update-desktop-database` | handled by Fedora's file triggers |
| services enabled at every install/upgrade | enabled on first install only; on upgrade your enable/disable choice is kept |

The Citrix binaries, libraries, web UI, scripts and configuration files are
byte-for-byte those of the `.deb`. File permissions match what the Citrix
postinst sets.

---

## 11. Files installed

```
/opt/Citrix/NSGClient/                     client, root helper, web UI, resources (from the .deb)
/opt/Citrix/NSGClient/bin/NSGClient        client binary, cap_net_raw=eip
/opt/Citrix/NSGClient/service/nsgverctl    root helper started by nsgverctl.service
/opt/Citrix/NSGClient/tmp/                 0700, staging area of the helper
/opt/Citrix/EPA/libepalib.so               EPA scan library
/usr/lib/systemd/system/nsgverctl.service
/usr/lib/systemd/system/csa-alwayson-setup.service
/usr/lib/systemd/system/csa-alwayson-handover.service
/usr/lib/systemd/system/csa-machine-tunnel.service
/etc/xdg/autostart/csa-alwayson-user.desktop
/etc/NetworkManager/conf.d/citrix_va.conf  Citrix_VA* devices unmanaged
/etc/iproute2/rt_tables.d/rt_csa.conf      routing table "csa"
/usr/share/applications/nsgclient.desktop  menu entry + citrixsso:// handler
/usr/libexec/nsgclient-launch              menu launcher, replaces a hung instance
/usr/share/pki/ca-trust-source/anchors/citrix-telemetry-chain.crt
/usr/share/polkit-1/rules.d/50-citrix-resolved-flush.rules
/usr/lib/sysctl.d/60-nsgclient-rp_filter.conf  loose reverse path filter (rp_filter = 2)
/usr/local/bin/NSGClient -> /opt/Citrix/NSGClient/bin/NSGClient
/var/lib/citrix-machine/                   (%ghost, machine tunnel state)
```

Per-user settings and logs are kept by the client in `~/.citrix`.

---

## 12. Upgrade and uninstall

**Upgrade** to a new client version: download the new `.deb`, rebuild, then

```bash
sudo dnf upgrade ./nsgclient-<new-version>-1.fc45.x86_64.rpm
```

The running client is stopped, the helper restarted, and your
`globalConfiguration.json` settings are merged into the new defaults.

**Uninstall**:

```bash
sudo dnf remove nsgclient
```

Services are stopped and disabled, runtime files are removed by rpm, the
system sysctl configuration is re-applied (rp_filter back to the distribution value), the CA
store is regenerated and NetworkManager reloaded. Left in place on purpose:
`~/.citrix` of each user and any non-empty `/var/lib/citrix-machine`.

---

## 13. Known limitations

- **Client autoupgrade from the gateway does not work.** The client upgrades
  itself with `dpkg`/`apt-get`. Ask your gateway administrator to keep
  *Linux Plugin Upgrade* set to *Never*, or just rebuild with the new `.deb`.
- **Always On mode 2** (handover from machine tunnel to user tunnel at login)
  relies on `pam-auth-update` and `/etc/pam.d/common-auth`, which exist only on
  Debian/Ubuntu. The normal user tunnel and Always On mode 1 are not affected.
- The client identifies itself to the gateway as an Ubuntu client
  (User-Agent). EPA policies that check the OS name may behave accordingly.
- `/etc/timezone` does not exist on Fedora; the client only uses it for
  telemetry metadata.
- **The client may hang after a disconnect** (Citrix bug, also with the
  official Ubuntu package). At startup `NSGClient` runs `pgrep NSGClient` and
  exits if it finds any instance, so an old one left without a window blocks
  every new start and the login fields never appear. From RPM release 4 the
  menu entry starts `/usr/libexec/nsgclient-launch`, which handles it:

  | Situation | What a click on the icon does |
  |---|---|
  | client running, no VPN tunnel | the old instance is stopped, a new one starts |
  | client running, VPN tunnel up | nothing is stopped, a notification explains how to restart |
  | browser login (`citrixsso://`) | handed over to the running client |

  To restart the client with the tunnel up, right-click the icon and choose
  *Restart client (drops the VPN)*.

  With an older RPM, or with the Ubuntu package, use
  [`extras/nsgclient-start.sh`](extras/nsgclient-start.sh), or
  `pkill -x NSGClient; sleep 2` before starting the client again.
- Not supported by Citrix: for client bugs, first reproduce on Ubuntu before
  opening a Citrix case.

---

## 14. Troubleshooting

| Symptom | Check |
|---|---|
| `dnf` says *nothing provides ...* | `rpm -qpR` the RPM and look for the missing item; open an issue with the Fedora version and the output |
| `rpm -i` fails with *does not verify: no signature* | use `sudo dnf install ./file.rpm`, or sign the RPM (section 6) |
| client does not start | run `/opt/Citrix/NSGClient/bin/NSGClient` from a terminal; `ldd` check from section 8 |
| VPN connects but no traffic | `journalctl -u nsgverctl -b`; `ip rule; ip route show table csa`; `sudo nft list ruleset` |
| no name resolution at all after installing (RHEL) | the two DNS setups are mixed. Check `readlink /etc/resolv.conf`, `systemctl is-active systemd-resolved` and `grep -r dns= /etc/NetworkManager/conf.d`, then complete setup A or B of section 7.1 b |
| *Connected*, but no corporate host answers, `TcpExtIPReversePathFilter` grows | strict `rp_filter`: section 7.1 c; check `sysctl net.ipv4.conf.Citrix_VA.rp_filter` (must be 2, or `all` must be 2) |
| `Citrix_VA` has DNS domains but no *DNS Servers* in `resolvectl status` | normal: the client sets only the search domains and proxies DNS queries through the tunnel itself |
| corporate names resolve to `100.64.x.x` | normal: addresses handed out by the client's DNS proxy |
| `libcurl.so.4: no version information available` on the terminal | harmless, see section 9 (`CURL_OPENSSL_4`) |
| tray icon does nothing after a NetworkManager restart | hung client instance: start the client from the menu again, or right-click → *Restart client* (section 13) |
| after a disconnect the client "does not start" (no login fields) | hung instance still running: fixed by the launcher of RPM release 4, section 13 |
| no name resolution after upgrading or removing the RPM with the VPN connected (release 4 or earlier) | rules of the old tunnel left behind: `sudo nft delete table ip csa_mangle`, or reboot. Fixed in release 5 |
| corporate names not resolved, public names OK | `sudo nft list ruleset \| grep 'dport 53'` must show the client's mark rule; if it does, check `rp_filter` (section 7.1 c) |
| password prompt for *flush DNS caches* at every connection | user not in `wheel`: `sudo usermod -aG wheel $USER`, then log in again |
| no tray icon on GNOME | log out/in after installing the RPM, then `gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com` |
| browser does not open the client after login | `xdg-mime query default x-scheme-handler/citrixsso` must return `nsgclient.desktop` |
| suspected SELinux denial | `sudo ausearch -m avc -ts recent` |
| `Citrix_VA` device managed by NetworkManager | `nmcli device` must show it *unmanaged*; `sudo systemctl reload NetworkManager` |

Useful logs:

```bash
journalctl -u nsgverctl -b
ls -l ~/.citrix/
```

---

## 15. Repository layout

```
.
├── README.md               this document
├── nsgclient.spec          RPM spec (Version taken from the .deb)
├── build_nsgclient_rpm.sh  build script (Fedora or Ubuntu host)
├── CHANGELOG.md
├── extras/
│   └── nsgclient-start.sh  clean restart of the client, for older RPMs and Ubuntu
├── LICENSE                 MIT, for the files of this repository only
└── .gitignore              keeps .deb/.rpm files and build trees out of git
```

Versioning: git tags follow the Citrix client version the recipe was tested
with (`v26.12.1`, ...).

---

## 16. Legal notes

- **No Citrix software is distributed here.** The Citrix End User Agreement
  does not allow redistributing the client, so this repository will never
  contain `.deb` or `.rpm` files, and no CI job or release publishes built
  RPMs. Please do not open pull requests that add them.
- Each user downloads the client from Citrix, accepts its license, and builds
  the RPM for their own use.
- Citrix, NetScaler and Citrix Secure Access are trademarks of Cloud Software
  Group, Inc. and/or its subsidiaries. They are used here only to identify the
  software the recipe works with.
- The RPM's `License:` tag is `Proprietary` because it describes the Citrix
  payload, not this recipe.

---

## 17. License

The files of this repository (spec file, build script, documentation) are
released under the [MIT License](LICENSE).
The Citrix Secure Access client is proprietary software of Cloud Software
Group, Inc., licensed under its own terms.
