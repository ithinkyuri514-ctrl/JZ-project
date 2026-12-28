#!/bin/bash
# Ubuntu 24.04: use a private extraction without changing installed packages.
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
if ! command -v valgrind >/dev/null || ! test -f /usr/include/valgrind/cachegrind.h; then
    pkg=$(mktemp -d /tmp/rotate-valgrind.XXXXXXXX)
    echo "Extracting the Ubuntu Valgrind package in $pkg"
    (cd "$pkg" && apt-get download valgrind && dpkg-deb -x valgrind*.deb env)
    export PATH="$pkg/env/usr/bin:$PATH"
    export VALGRIND_LIB="$pkg/env/usr/libexec/valgrind"
    export C_INCLUDE_PATH="$pkg/env/usr/include${C_INCLUDE_PATH:+:$C_INCLUDE_PATH}"
fi
exec bash "$root/run.sh"
