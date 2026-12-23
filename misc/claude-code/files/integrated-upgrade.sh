#!/bin/sh
set -eu
ulimit -c 0
D=$(cd "$(dirname "$0")" && pwd)
PYTHON=${PYTHON:-python3.12}
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
elf=$1 kit=$2 version=$3
. "$D/integrated-extract.sh"
extract_graph "$elf" original.graph
"$PYTHON" "$D/format6-cells.py" "$elf" original.graph "$kit/bun-pristine" ids.json
cmp ids.json "$kit/ids.json"
for check in classes host; do
    "$PYTHON" "$D/format6-$check.py" "$elf" "$kit/bun-pristine" original.graph >"$check.log"
    cat "$check.log"
    awk '$2 == "->" {print $1, $3}' "$check.log" | sort -n >"$check.map"
    diff -u "$D/$check.map" "$check.map"
done
"$PYTHON" "$D/translate.py" "$elf" "$kit" "$version"
[ "$version" != --inspect ] || exit 0
mkdir smoke-home
for flag in --version --help; do
    env -i PATH=/bin:/usr/bin HOME="$PWD/smoke-home" TMPDIR="$PWD/smoke-home" \
        JSC_SIGNAL_FOR_GC=65 FREEBSD_AOT_SEGMENTER=1 DISABLE_AUTOUPDATER=1 \
        BUN_CRASH_REPORT_URL= BUN_ENABLE_CRASH_REPORTING=0 \
        ANTHROPIC_BASE_URL=http://127.0.0.1:1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
        BUN_FEATURE_FLAG_INTERNAL_FOR_TESTING=1 BUN_JSC_crashIfInterpreterIsUsed=1 \
        timeout -k 2 20 "$kit/bun-int" --aot-program-file="$PWD/trial.graph" \
        --aot-program-argv0=claude "$flag" </dev/null >"output$flag"
done
grep -Fx "$version (Claude Code)" output--version
grep -q 'Usage:' output--help
