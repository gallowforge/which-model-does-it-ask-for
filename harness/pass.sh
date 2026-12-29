#!/usr/bin/env bash
# pass.sh PASS [NAME...]   one pass over the start list as a unit of the user's systemd: nice 10, 6 GB of memory and 1 GB of swap for everything together (retire-count.slice), 4 GB for one install or run.
# It ends when the pass ends. The same command goes on after an interruption. Log: out/PASS/run.log. pass2 refuses to start on the day on which pass1 started, and before pass1 is complete.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); root=$(dirname "$here"); pass=$1; shift; cd "$root"
sha256sum -c --quiet data/CHECKSUMS || { echo "a frozen file has changed" >&2; exit 1; }
if [ "$pass" = pass2 ]; then
  [ "$(cut -c1-10 out/pass1/STARTED)" != "$(date +%F)" ] || { echo "pass 2 needs another day than pass 1" >&2; exit 1; }
  tail -n 1 out/pass1/run.log | /usr/bin/grep -q '^ALL DONE 295$' || { echo "pass 1 is not complete" >&2; exit 1; }
fi
mkdir -p "out/$pass" "$XDG_RUNTIME_DIR/systemd/user"; [ -e "out/$pass/STARTED" ] || date +%FT%T%:z > "out/$pass/STARTED"
printf '[Slice]\nMemoryMax=6G\nMemorySwapMax=1G\n' > "$XDG_RUNTIME_DIR/systemd/user/retire-count.slice"; systemctl --user daemon-reload
echo "--- $(date +%FT%T%:z) $(uv --version) | node $(node --version) | $("$HOME/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12" --version) | $(uname -r) | commit $(git rev-parse HEAD 2>/dev/null || echo none)" >> "out/$pass/run.log"
exec systemd-run --user --wait --collect -q --unit "retire-$pass" --slice retire-count.slice -p Nice=10 -p MemoryMax=6G -p MemorySwapMax=1G -p "WorkingDirectory=$root" -p "StandardOutput=append:$root/out/$pass/run.log" -p "StandardError=append:$root/out/$pass/run.log" \
  --setenv "PATH=$PATH" /usr/bin/python3 "$here/count.py" "$pass" "$@"
