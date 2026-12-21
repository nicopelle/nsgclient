#!/bin/bash
# =============================================================================
# nsgclient-start.sh - clean start of the Citrix Secure Access client.
#
# Copyright (c) 2026 Nicola Pellegrin <nicopelle@libero.it>
# SPDX-License-Identifier: MIT
#
# After a disconnect, NSGClient may stay alive in the background; starting it
# again then only hands the request over to the stale instance, and the login
# window (user, password, OTP) never appears. Seen with the official Ubuntu
# package and with the Fedora/RHEL RPM alike.
#
# This script stops a running NSGClient (plain SIGTERM, so nsgverctl can clean
# up routes and nft rules) and starts a new one. It refuses to go on if the old
# instance does not exit within 5 seconds.
#
# WARNING: stopping the client drops an active VPN connection. Use it to
# reconnect, not while you are connected.
#
# Install: install -D -m 755 nsgclient-start.sh ~/bin/nsgclient-start.sh
# =============================================================================
set -u

NSG=/opt/Citrix/NSGClient/bin/NSGClient
LOG=${TMPDIR:-/tmp}/nsgclient.$USER.log

[ -x "$NSG" ] || { echo "ERROR: $NSG not found" >&2; exit 1; }

if pgrep -x NSGClient >/dev/null; then
    echo ">> stopping stale NSGClient (PID $(pgrep -x NSGClient | tr '\n' ' '))"
    pkill -x NSGClient
    for _ in 1 2 3 4 5; do
        pgrep -x NSGClient >/dev/null || break
        sleep 1
    done
    if pgrep -x NSGClient >/dev/null; then
        echo "ERROR: NSGClient still running after 5s (PID $(pgrep -x NSGClient | tr '\n' ' ')), not starting a new one" >&2
        exit 1
    fi
fi

nohup "$NSG" >"$LOG" 2>&1 &
echo ">> NSGClient started (PID $!), log: $LOG"
