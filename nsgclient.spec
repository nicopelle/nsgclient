# =============================================================================
# nsgclient.spec - Citrix Secure Access (NetScaler Gateway) client for Fedora
# Repackages the official Debian package nsginstaller64.deb (nsgclient) as RPM.
#
# Copyright (c) 2026 Nicola Pellegrin <nicopelle@libero.it>
# SPDX-License-Identifier: MIT  (this spec file only; the Citrix payload is
# proprietary and is NOT part of this project - see README.md)
#
# Unofficial project, not affiliated with or endorsed by Cloud Software Group.
#
# Build:   rpmbuild -bb --define "nsg_version 26.12.1" nsgclient.spec
#          (Source0 = nsginstaller64.deb placed in %%{_sourcedir})
#          or simply: ./build_nsgclient_rpm.sh /path/to/nsginstaller64.deb
# Install: sudo dnf install ./nsgclient-<version>-1.fc45.x86_64.rpm
#          (not "rpm -i": on Fedora 45 rpm refuses unsigned packages)
#
# Dependency mapping Ubuntu 26.10 -> Fedora 45
#   libssl3t64 (OpenSSL 3 next to 4)      -> openssl3-libs   (auto: libssl.so.3)
#   libnl-route-3-200, libnl-3-200        -> libnl3          (auto: soname)
#   libnl-cli-3-200, libnl-genl-3-200     -> not needed: no binary links or dlopens them
#   libpugixml1v5                         -> pugixml         (auto: soname)
#   libayatana-appindicator3-1            -> libayatana-appindicator-gtk3 (auto)
#   libwebkit2gtk-4.1-0                   -> webkit2gtk4.1 + javascriptcoregtk4.1 (auto)
#   libnm0 / libnotify4 / libxss1         -> NetworkManager-libnm / libnotify / libXScrnSaver (auto)
#   libcurl4 / libarchive13 / libsystemd0 -> libcurl / libarchive / systemd-libs (auto)
#   iptables                              -> nftables (binaries call /usr/sbin/nft, never iptables)
#   resolvconf                            -> systemd-resolved (binaries use /usr/bin/resolvectl)
#   iproute2 / gnupg / libgpgme           -> iproute / gnupg2 / gpgme (gpgme only for autoupgrade)
#   polkit rule for DNS cache flush       -> shipped in the package, group wheel
#   ubuntu-appindicators@ubuntu.com       -> gnome-shell-extension-appindicator (Recommends)
# =============================================================================

%{!?nsg_version: %global nsg_version 26.12.1}
%{!?_unitdir:    %global _unitdir /usr/lib/systemd/system}

%global nsgdir   /opt/Citrix/NSGClient

# Prebuilt proprietary binaries: no debuginfo, strip, build-id links, bytecompile
%global debug_package %{nil}
%global __os_install_post %{nil}
%global _build_id_links none
%undefine _missing_build_ids_terminate_build

# Private libraries in /opt must not be exported as system Provides
%global __provides_exclude_from ^/opt/Citrix/.*$
# ...nor required as external dependencies. CURL_OPENSSL_4 is the symbol
# version tag of Debian's libcurl: Fedora's libcurl has no versioned symbols,
# so the dynamic loader accepts it, but dnf would find no Provides with that tag.
%global __requires_exclude ^(libcsawebui\\.so|libsentry\\.so|libAnalyticsInterface\\.so|libepalib\\.so|libcurl\\.so\\.4\\(CURL_OPENSSL_4\\)).*$

# Orderly stop, shared by %%pre and %%preun. nsgverctl removes the tunnel, the
# routing rules and the nft table when the client exits, so it must be stopped
# only after that. Whatever is left is removed here: a leftover "dport 53" rule
# keeps sending every DNS query into a tunnel that no longer exists.
%global stop_client %{expand:
if pkill -x NSGClient >/dev/null 2>&1; then
    for i in 1 2 3 4 5 6 7 8; do
        if ! pgrep -x NSGClient >/dev/null 2>&1 && [ ! -e /sys/class/net/Citrix_VA ]; then break; fi
        sleep 1
    done
fi
systemctl stop nsgverctl.service >/dev/null 2>&1 || :
nft delete table ip csa_mangle >/dev/null 2>&1 || :
for i in 1 2 3 4 5 6 7 8; do
    ip rule del fwmark 0xc5a00001 >/dev/null 2>&1 || break
done
ip link delete Citrix_VA >/dev/null 2>&1 || :
}

Name:           nsgclient
Version:        %{nsg_version}
Release:        5%{?dist}
Summary:        Citrix Secure Access (NetScaler Gateway) VPN client
License:        Proprietary
URL:            https://www.citrix.com/downloads/citrix-secure-access/plug-ins/citrix-secure-access-client-for-linux.html
Vendor:         Cloud Software Group, Inc.
Packager:       Nicola Pellegrin <nicopelle@libero.it>
Source0:        nsginstaller64.deb
ExclusiveArch:  x86_64

BuildRequires:  binutils
BuildRequires:  tar

# Libraries (OpenSSL 3, webkit2gtk4.1, libnm, libnl3, pugixml, ayatana, ...)
# come from rpm's automatic dependency generator, reading the ELF sonames of
# the Citrix binaries. Listed here: only external commands used by the
# binaries and by the scriptlets.
Requires:       NetworkManager
Requires:       iproute
Requires:       nftables
Requires:       systemd-resolved
Requires:       polkit
Requires:       ca-certificates
Requires:       xdg-utils
Requires:       tar
Requires:       procps-ng
Requires:       util-linux
Requires:       python3
Requires(pre):  procps-ng
Requires(pre):  iproute
Requires(pre):  nftables
Requires(pre):  systemd
Requires(post): python3
Requires(post): systemd
Requires(post): ca-certificates
Requires(postun): ca-certificates
Requires(postun): systemd

# gpgme: signature check of autoupgrade packages (which cannot apply on Fedora: they use dpkg)
Recommends:     gpgme
Recommends:     gnupg2
# Tray icon on GNOME (equivalent of ubuntu-appindicators@ubuntu.com)
Recommends:     (gnome-shell-extension-appindicator if gnome-shell)

%description
Citrix Secure Access is the Linux VPN client for connecting to an enterprise
network via NetScaler Gateway. This package is a repack for Fedora and
RHEL 10.x of the official Debian package (nsginstaller64.deb, nsgclient
%{version}). Same payload; systemd units moved to /usr/lib/systemd/system;
Debian-only post-install steps replaced by their Fedora/RHEL equivalents
(update-ca-trust, polkit rule for the wheel group, file capabilities set
by rpm, loose rp_filter via sysctl.d).
One RPM for Fedora and RHEL 10.x: the release suffix only records the
build target. RHEL 10.x needs EPEL 10 + CRB and systemd-resolved, see
https://github.com/nicopelle/nsgclient

%prep
%setup -q -c -T
ar x %{SOURCE0}
mkdir -p data control
tar -xf data.tar.*    -C data
tar -xf control.tar.* -C control
grep -q '^Package: nsgclient$' control/control
grep -q '^Version: %{version}$' control/control

%build
# nothing to compile

%install
S=$PWD/data
NSG=%{buildroot}%{nsgdir}

install -d %{buildroot}/opt
cp -a $S/opt/Citrix %{buildroot}/opt/

# Final permissions identical to those set by the Citrix postinst
chmod -R 755 $NSG
chmod 644 $NSG/globalConfiguration.conf $NSG/globalConfiguration.json $NSG/bin/nsgclient.desktop
chmod 444 $NSG/citrix_va.conf $NSG/rt_csa.conf $NSG/pubkey.asc $NSG/citrix-telemetry-chain.crt
chmod 755 %{buildroot}/opt/Citrix %{buildroot}/opt/Citrix/EPA
install -d -m 700 $NSG/tmp

# systemd units: /lib/systemd/system (Debian) -> %{_unitdir}
install -d %{buildroot}%{_unitdir}
install -p -m 644 $S/lib/systemd/system/*.service %{buildroot}%{_unitdir}/

# Per-user Always On autostart (no-op without /etc/citrix/alwayson.conf)
install -D -p -m 644 $S/etc/xdg/autostart/csa-alwayson-user.desktop \
    %{buildroot}%{_sysconfdir}/xdg/autostart/csa-alwayson-user.desktop

# Files the Debian postinst copied by hand: here they are owned by the package
install -D -p -m 644 $S/opt/Citrix/NSGClient/citrix_va.conf \
    %{buildroot}%{_sysconfdir}/NetworkManager/conf.d/citrix_va.conf
install -D -p -m 644 $S/opt/Citrix/NSGClient/rt_csa.conf \
    %{buildroot}%{_sysconfdir}/iproute2/rt_tables.d/rt_csa.conf
install -D -p -m 644 $S/opt/Citrix/NSGClient/bin/nsgclient.desktop \
    %{buildroot}%{_datadir}/applications/nsgclient.desktop

# Menu launcher: replaces a hung client instance instead of being blocked by it
install -d %{buildroot}/usr/libexec
cat > %{buildroot}/usr/libexec/nsgclient-launch <<'LAUNCH'
#!/bin/bash
# nsgclient-launch - menu launcher of the Citrix Secure Access client.
# Copyright (c) 2026 Nicola Pellegrin <nicopelle@libero.it>, MIT
#
# At startup NSGClient runs "pgrep NSGClient" and exits ("already running") if
# it finds any instance, even one that hangs without a window after a
# disconnect. This launcher stops such an instance first:
#   no VPN tunnel   -> the old instance is stopped, a new one is started
#   VPN tunnel up   -> nothing is stopped, so a click never drops the VPN
#   --restart       -> always stop and start (menu action, drops the VPN)
#   URL argument    -> browser login (citrixsso://): handed to the client as is
# Do not rename it to anything containing "NSGClient": the client would find it.

NSG=/opt/Citrix/NSGClient/bin/NSGClient
ICON=/opt/Citrix/NSGClient/resx/images/icon_vpn.png

running()   { pgrep -u "$UID" -x NSGClient >/dev/null; }
tunnel_up() { compgen -G '/sys/class/net/Citrix_VA*' >/dev/null; }
notify()    { echo "$1: $2" >&2; notify-send -i "$ICON" "$1" "$2" 2>/dev/null || :; }
wait_exit() { for _ in {1..10}; do running || return 0; sleep 0.5; done; return 1; }

restart=
if [ "${1:-}" = --restart ]; then restart=1; shift; fi

if [ -z "${1:-}" ] && running; then
    if [ -z "$restart" ] && tunnel_up; then
        notify "Citrix VPN is active" "If the client does not respond, right-click its icon and choose Restart client."
    else
        pkill -u "$UID" -x NSGClient
        # SIGKILL only without a tunnel: nothing is left behind to clean up
        wait_exit || { tunnel_up || pkill -KILL -u "$UID" -x NSGClient; wait_exit; } || {
            notify "Citrix client not restarted" "The old instance (PID $(pgrep -u "$UID" -x NSGClient | xargs)) does not exit."
            exit 1
        }
        sleep 1
    fi
fi
exec "$NSG" "$@"
LAUNCH
chmod 755 %{buildroot}/usr/libexec/nsgclient-launch
DESKTOP=%{buildroot}%{_datadir}/applications/nsgclient.desktop
sed -i -e 's|^Exec=%{nsgdir}/bin/NSGClient|Exec=/usr/libexec/nsgclient-launch|' \
       -e '/^Exec=/a Actions=restart;' $DESKTOP
cat >> $DESKTOP <<'ACTION'

[Desktop Action restart]
Name=Restart client (drops the VPN)
Name[it]=Riavvia il client (interrompe la VPN)
Exec=/usr/libexec/nsgclient-launch --restart
ACTION
grep -q '^Exec=/usr/libexec/nsgclient-launch %%u$' $DESKTOP
# Telemetry intermediate CA: /usr/local/share/ca-certificates -> Fedora trust store
install -D -p -m 644 $S/opt/Citrix/NSGClient/citrix-telemetry-chain.crt \
    %{buildroot}%{_datadir}/pki/ca-trust-source/anchors/citrix-telemetry-chain.crt

# /usr/local/bin/NSGClient is hardcoded in the binary
install -d %{buildroot}/usr/local/bin
ln -s ../../..%{nsgdir}/bin/NSGClient %{buildroot}/usr/local/bin/NSGClient

# Loose reverse path filter: the tunnel routes by fwmark (table csa), so with
# strict rp_filter (RHEL default: default.rp_filter=1) the kernel drops every
# reply that arrives on Citrix_VA. Ubuntu and Fedora already use 2 (loose).
install -d %{buildroot}/usr/lib/sysctl.d
cat > %{buildroot}/usr/lib/sysctl.d/60-nsgclient-rp_filter.conf <<'SYSCTL'
# Citrix Secure Access (nsgclient): loose reverse path filtering.
# Effective value per interface = max(all, <iface>); "default" covers the
# Citrix_VA device, which is recreated at every connection.
net.ipv4.conf.all.rp_filter = 2
net.ipv4.conf.default.rp_filter = 2
SYSCTL
chmod 644 %{buildroot}/usr/lib/sysctl.d/60-nsgclient-rp_filter.conf

# DNS cache flush without password prompt (group wheel on Fedora)
install -d %{buildroot}%{_datadir}/polkit-1/rules.d
cat > %{buildroot}%{_datadir}/polkit-1/rules.d/50-citrix-resolved-flush.rules <<'EOF'
// Citrix Secure Access flushes the systemd-resolved cache on every connection:
// without this rule the password prompt keeps coming back.
polkit.addRule(function(action, subject) {
    if (action.id == "org.freedesktop.resolve1.flush-caches" &&
        subject.local && subject.active &&
        subject.isInGroup("wheel")) {
        return polkit.Result.YES;
    }
});
EOF
chmod 644 %{buildroot}%{_datadir}/polkit-1/rules.d/50-citrix-resolved-flush.rules

# Files created at runtime: %%ghost, so rpm removes them on uninstall
for f in globalConfiguration.json.old nft_commands.txt .socketpath; do
    touch $NSG/$f
done
install -d -m 700 %{buildroot}/var/lib/citrix-machine

# File list of /opt/Citrix/NSGClient, minus the entries with special attributes
( cd %{buildroot}
  find .%{nsgdir} -mindepth 1 -type d ! -path ".%{nsgdir}/tmp" | sed 's|^\.|%%dir |'
  find .%{nsgdir} \( -type f -o -type l \) \
      ! -path ".%{nsgdir}/bin/NSGClient" \
      ! -path ".%{nsgdir}/globalConfiguration.json" \
      ! -path ".%{nsgdir}/globalConfiguration.json.old" \
      ! -path ".%{nsgdir}/nft_commands.txt" \
      ! -path ".%{nsgdir}/.socketpath" | sed 's|^\.||'
) | sort > nsgclient.files

%pre
NSG=%{nsgdir}
%{stop_client}
# The shared /opt/Citrix directories must be owned by root
for d in /opt/Citrix /opt/Citrix/EPA; do
    if [ -d "$d" ] && [ ! -L "$d" ]; then
        chown root:root "$d"
        chmod 755 "$d"
    fi
done
# Upgrade: copy of the current preferences for the merge in %%post
# (instead of the mv of the Debian preinst; install replaces the target without following it)
if [ -d "$NSG" ] && [ ! -L "$NSG" ]; then
    if [ -f "$NSG/globalConfiguration.json" ]; then
        install -p -m 0644 -o root -g root "$NSG/globalConfiguration.json" "$NSG/globalConfiguration.json.old" || :
    else
        echo '{}' | install -m 0644 -o root -g root /dev/stdin "$NSG/globalConfiguration.json.old" || :
    fi
fi
exit 0

%post
NSG=%{nsgdir}
# Citrix merge of the globalConfiguration.json preferences (isolated python, -I)
if [ -f "$NSG/globalConfiguration.json.old" ]; then
    python3 -I "$NSG/save_globalConf_pref.py" >/dev/null 2>&1 || :
fi
chown -R root:root "$NSG"
chmod 644 "$NSG/globalConfiguration.json"
chmod 700 "$NSG/tmp" 2>/dev/null || :
update-ca-trust >/dev/null 2>&1 || :
/usr/lib/systemd/systemd-sysctl /usr/lib/sysctl.d/60-nsgclient-rp_filter.conf >/dev/null 2>&1 || :
systemctl daemon-reload >/dev/null 2>&1 || :
systemctl reload NetworkManager.service >/dev/null 2>&1 || :
if [ $1 -eq 1 ]; then
    # first install: enable the services as the Debian postinst does
    systemctl enable nsgverctl.service csa-alwayson-setup.service >/dev/null 2>&1 || :
fi
systemctl restart nsgverctl.service >/dev/null 2>&1 || :
# Always On: no-op when /etc/citrix/alwayson.conf is missing (ConditionPathExists)
systemctl start csa-alwayson-setup.service >/dev/null 2>&1 || :
exit 0

%preun
if [ $1 -eq 0 ]; then
    systemctl disable --now csa-alwayson-setup.service csa-alwayson-handover.service \
        csa-machine-tunnel.service >/dev/null 2>&1 || :
    %{stop_client}
    systemctl disable nsgverctl.service >/dev/null 2>&1 || :
fi
exit 0

%postun
update-ca-trust >/dev/null 2>&1 || :
systemctl daemon-reload >/dev/null 2>&1 || :
if [ $1 -eq 0 ]; then
    systemctl reload NetworkManager.service >/dev/null 2>&1 || :
    # re-apply the system sysctl configuration (restores the distribution rp_filter)
    /usr/lib/systemd/systemd-sysctl >/dev/null 2>&1 || :
fi
exit 0

%files -f nsgclient.files
%dir %attr(0755,root,root) /opt/Citrix
%dir %attr(0755,root,root) %{nsgdir}
%dir %attr(0755,root,root) /opt/Citrix/EPA
/opt/Citrix/EPA/libepalib.so
%caps(cap_net_raw=eip) %attr(0755,root,root) %{nsgdir}/bin/NSGClient
%verify(not md5 size mtime) %attr(0644,root,root) %{nsgdir}/globalConfiguration.json
%dir %attr(0700,root,root) %{nsgdir}/tmp
%ghost %attr(0644,root,root) %{nsgdir}/globalConfiguration.json.old
%ghost %attr(0644,root,root) %{nsgdir}/nft_commands.txt
%ghost %attr(0644,root,root) %{nsgdir}/.socketpath
%{_unitdir}/nsgverctl.service
%{_unitdir}/csa-alwayson-setup.service
%{_unitdir}/csa-alwayson-handover.service
%{_unitdir}/csa-machine-tunnel.service
%config(noreplace) %{_sysconfdir}/xdg/autostart/csa-alwayson-user.desktop
%config(noreplace) %{_sysconfdir}/NetworkManager/conf.d/citrix_va.conf
%dir %{_sysconfdir}/iproute2
%dir %{_sysconfdir}/iproute2/rt_tables.d
%config(noreplace) %{_sysconfdir}/iproute2/rt_tables.d/rt_csa.conf
%{_datadir}/applications/nsgclient.desktop
/usr/libexec/nsgclient-launch
%{_datadir}/pki/ca-trust-source/anchors/citrix-telemetry-chain.crt
%{_datadir}/polkit-1/rules.d/50-citrix-resolved-flush.rules
/usr/lib/sysctl.d/60-nsgclient-rp_filter.conf
/usr/local/bin/NSGClient
%ghost %dir %attr(0700,root,root) /var/lib/citrix-machine

%changelog
* Thu Dec 24 2026 Nicola Pellegrin <nicopelle@libero.it> - 26.12.1-5
- Upgrade or removal with the VPN connected no longer leaves the nft table and
  the routing rules of the tunnel behind (DNS stopped working)

* Thu Dec 24 2026 Nicola Pellegrin <nicopelle@libero.it> - 26.12.1-4
- Menu launcher /usr/libexec/nsgclient-launch: a client instance left hanging
  without a VPN tunnel is replaced instead of blocking the new one
- Menu entry: new action "Restart client"

* Mon Dec 21 2026 Nicola Pellegrin <nicopelle@libero.it> - 26.12.1-3
- %%description mentions RHEL 10.x and the single RPM for both distributions
- /usr/local/bin/NSGClient is now a relative symlink

* Sun Dec 20 2026 Nicola Pellegrin <nicopelle@libero.it> - 26.12.1-2
- sysctl.d drop-in with loose rp_filter (2): with the RHEL 10 default strict
  mode (1) the kernel drops all replies arriving on Citrix_VA (fwmark routing)

* Sun Dec 20 2026 Nicola Pellegrin <nicopelle@libero.it> - 26.12.1-1
- Repack of nsginstaller64.deb 26.12.1 for Fedora 45
- systemd units in /usr/lib/systemd/system, cap_net_raw via %%caps
- update-ca-trust instead of update-ca-certificates
- polkit rule for systemd-resolved flush-caches, group wheel
- Excluded Provides/Requires of the private libraries and the CURL_OPENSSL_4 tag
