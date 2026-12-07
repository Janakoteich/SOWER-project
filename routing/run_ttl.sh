#!/bin/bash
# TTL sweep (Fig. 17): 4 protocols x TTL {240,180,120,60,30} min x runs 1-5.
# TTL 300 min is covered by the main experiment (run_main.sh).
# Reports go to results/reports_ttl/ttl<T>/. Resumable.
# Usage: ONE_HOME=/path/to/the-one ./run_ttl.sh   [PARALLEL=4]
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
cd "${ONE_HOME:?set ONE_HOME to your ONE simulator folder}"
mkdir -p "$HERE/.tmp"
for t in 240 180 120 60 30; do
  mkdir -p "$HERE/results/reports_ttl/ttl$t"
  printf 'Group.msgTtl = %s\nReport.reportDir = %s\n' $t "$HERE/results/reports_ttl/ttl$t" > "$HERE/.tmp/ttl_$t.txt"
done
export HERE CP=target:lib/ECLA.jar:lib/DTNConsoleConnection.jar
for t in 240 180 120 60 30; do
  for v in Epidemic Prophet SprayAndWait BatonRelay; do
    for i in $(seq 1 5); do
      grep -qs relayed "$HERE/results/reports_ttl/ttl$t/${v}_run${i}_MessageStatsReport.txt" || echo "$t $v $i"
    done
  done
done | xargs -P "${PARALLEL:-4}" -n 3 bash -c '
  java -Xmx1G -cp $CP core.DTNSim -b $2:$2 "$HERE/settings/scenario.txt" \
       "$HERE/settings/variant_$1.txt" "$HERE/.tmp/ttl_$0.txt" > /dev/null 2>&1
  echo "$(date +%T) done ttl $0 $1 run $2"'
