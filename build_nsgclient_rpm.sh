#!/bin/bash
# =============================================================================
# build_nsgclient_rpm.sh - builds the Fedora RPM of the Citrix Secure Access
# client from the official nsginstaller64.deb.
#
# Copyright (c) 2026 Nicola Pellegrin <nicopelle@libero.it>
# SPDX-License-Identifier: MIT
#
# Usage: ./build_nsgclient_rpm.sh /path/to/nsginstaller64.deb [nsgclient.spec]
# Env:   WORKDIR       rpmbuild topdir           (default: ~/rpmbuild-nsgclient)
#        DIST          release suffix            (default: .fc45 outside Fedora,
#                                                  the system one on Fedora;
#                                                  DIST=.el10 for RHEL 10,
#                                                  DIST= (empty) for no suffix)
#        RPM_SIGN_KEY  GPG uid/keyid to sign the RPM with rpmsign (optional)
#
# Requirements: Fedora        -> sudo dnf install rpm-build binutils tar
#                                (rpm-sign gnupg2 to sign)
#               Ubuntu/Debian -> sudo apt-get install rpm binutils
# =============================================================================
set -euo pipefail

DEB=${1:-}
SPEC=${2:-$(dirname "$(readlink -f "$0")")/nsgclient.spec}
WORKDIR=${WORKDIR:-$HOME/rpmbuild-nsgclient}

die() { echo "ERROR: $*" >&2; exit 1; }

[ -n "$DEB" ]  || die "usage: $0 /path/to/nsginstaller64.deb [nsgclient.spec]"
[ -f "$DEB" ]  || die "file not found: $DEB"
[ -f "$SPEC" ] || die "spec not found: $SPEC"
for t in rpmbuild rpm ar tar; do
    command -v "$t" >/dev/null 2>&1 || die "missing command '$t'"
done

DEB=$(readlink -f "$DEB")
SPEC=$(readlink -f "$SPEC")

# --- version from the .deb control file (no dpkg-deb: must also run on Fedora)
mkdir -p "$WORKDIR"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS,tmp}
CTL_MEMBER=$(ar t "$DEB" | grep '^control\.tar' || true)
[ -n "$CTL_MEMBER" ] || die "$DEB does not look like a Debian package (no control.tar.*)"
( cd "$WORKDIR/tmp" && ar x "$DEB" "$CTL_MEMBER" && tar -xf "$CTL_MEMBER" ./control )
PKG=$(sed -n 's/^Package: *//p' "$WORKDIR/tmp/control")
VER=$(sed -n 's/^Version: *//p' "$WORKDIR/tmp/control")
ARCH=$(sed -n 's/^Architecture: *//p' "$WORKDIR/tmp/control")
[ "$PKG" = nsgclient ] || die "unexpected package: '$PKG' (expected nsgclient)"
[ "$ARCH" = amd64 ]    || die "unexpected architecture: '$ARCH' (expected amd64)"
[[ $VER =~ ^[0-9][0-9.]*$ ]] || die "version not usable as rpm Version: '$VER'"
echo ">> nsgclient $VER ($ARCH) from $DEB"

# --- sources into the topdir (install overwrites, nothing gets deleted)
install -m 0644 "$DEB"  "$WORKDIR/SOURCES/nsginstaller64.deb"
install -m 0644 "$SPEC" "$WORKDIR/SPECS/nsgclient.spec"

# --- dist: the system one on Fedora, .fc45 elsewhere
DEFINES=(--define "_topdir $WORKDIR" --define "nsg_version $VER")
if [ -n "${DIST+set}" ]; then
    DIST_VALUE=$DIST
    [ -n "$DIST_VALUE" ] || DIST_VALUE='%{nil}'
    DEFINES+=(--define "dist $DIST_VALUE")
elif ! grep -qx 'ID=fedora' /etc/os-release 2>/dev/null; then
    DEFINES+=(--define "dist .fc45")
fi
# On non-rpm hosts (Ubuntu) the rpm database is empty: BuildRequires cannot be checked
# and its default dbpath (/var/lib/rpm) may not exist: queries get a private one
NODEPS=()
QDB=()
if ! rpm -q --quiet rpm 2>/dev/null; then
    NODEPS=(--nodeps)
    mkdir -p "$WORKDIR/rpmdb"
    QDB=(--dbpath "$WORKDIR/rpmdb")
fi

echo ">> rpmbuild -bb ${NODEPS[*]:-}"
rpmbuild -bb "${NODEPS[@]}" "${DEFINES[@]}" "$WORKDIR/SPECS/nsgclient.spec"

# shellcheck disable=SC2012  # fixed, rpmbuild-generated file names
RPM_FILE=$(ls -1t "$WORKDIR"/RPMS/x86_64/nsgclient-"$VER"-*.x86_64.rpm | head -n 1)
[ -f "$RPM_FILE" ] || die "RPM not found in $WORKDIR/RPMS/x86_64"

if [ -n "${RPM_SIGN_KEY:-}" ]; then
    command -v rpmsign >/dev/null 2>&1 || die "missing rpmsign (dnf install rpm-sign)"
    echo ">> signing with key '$RPM_SIGN_KEY'"
    rpmsign --define "_gpg_name $RPM_SIGN_KEY" --addsign "$RPM_FILE"
fi

echo
echo ">> RPM:          $RPM_FILE"
echo ">> Requires:"
rpm -qp "${QDB[@]}" --requires "$RPM_FILE" | grep -v '^rpmlib(' | sed 's/^/     /'
echo ">> Capabilities:"
rpm -qp "${QDB[@]}" --filecaps "$RPM_FILE" | grep -F 'cap_' | sed 's/^/     /'
echo
echo "Install on Fedora:  sudo dnf install $RPM_FILE"
