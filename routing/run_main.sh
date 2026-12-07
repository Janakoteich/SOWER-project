#!/bin/bash
# Main experiment (Tables 11-13): 7 router variants x 20 paired runs.
# Reports go to results/reports_main/. Runs that already have a complete
# report are skipped, so the script can be resumed.
# Usage: ONE_HOME=/path/to/the-one ./run_main.sh   [PARALLEL=4]
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
cd "${ONE_HOME:?set ONE_HOME to your ONE simulator folder}"
mkdir -p "$HERE/results/reports_main" "$HERE/.tmp"
printf 'Report.reportDir = %s\n' "$HERE/results/reports_main" > "$HERE/.tmp/report_main.txt"
export HERE CP=target:lib/ECLA.jar:lib/DTNConsoleConnection.jar
for v in BatonRelay BatonRelayReversed BatonRelayNoisy BatonRelayRandom SprayAndWait Prophet Epidemic; do
  for i in $(seq 1 20); do
    grep -qs relayed "$HERE/results/reports_main/${v}_run${i}_MessageStatsReport.txt" || echo "$v $i"
  done
done | xargs -P "${PARALLEL:-4}" -n 2 bash -c '
  java -Xmx1G -cp $CP core.DTNSim -b $1:$1 "$HERE/settings/scenario.txt" \
       "$HERE/settings/variant_$0.txt" "$HERE/.tmp/report_main.txt" > /dev/null 2>&1
  echo "$(date +%T) done $0 run $1"'
