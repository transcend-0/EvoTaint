#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TAIE_JAR="${TAI_E_JAR:-$ROOT_DIR/baseline/taie/tai-e-all.jar}"
TAINT_CONFIG="${1:-$ROOT_DIR/baseline/taie/taint-config-base.yml}"
OUT_DIR="${2:-$ROOT_DIR/baseline/taie/tai-e-output}"

# Resolve Java 17+ runtime cleanly across environments
if [[ -n "${JDK17_HOME:-}" && -x "${JDK17_HOME}/bin/java" ]]; then
  JAVA_BIN="${JDK17_HOME}/bin/java"
  JRE_DIR="${JDK17_HOME}"
elif [[ -n "${JAVA_HOME:-}" && -x "${JAVA_HOME}/bin/java" ]]; then
  JAVA_BIN="${JAVA_HOME}/bin/java"
  JRE_DIR="${JAVA_HOME}"
elif [[ -x "$ROOT_DIR/.tools/jdk17/bin/java" ]]; then
  JAVA_BIN="$ROOT_DIR/.tools/jdk17/bin/java"
  JRE_DIR="$ROOT_DIR/.tools/jdk17"
elif command -v java >/dev/null 2>&1; then
  JAVA_BIN="$(command -v java)"
  JRE_DIR="$(dirname "$(dirname "$(readlink -f "$JAVA_BIN")")")"
else
  echo "Error: Java 17+ not found. Please install JDK 17+ or set JAVA_HOME." >&2
  exit 1
fi

if [[ ! -f "$TAIE_JAR" ]]; then
  echo "Tai-e JAR not found at $TAIE_JAR; running download_taie.sh ..."
  bash "$ROOT_DIR/baseline/taie/download_taie.sh" "$TAIE_JAR"
fi

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

JRE_ARGS=()
if [[ -n "${JRE_DIR:-}" && -d "$JRE_DIR" ]]; then
  JRE_ARGS=(--jre-dir "$JRE_DIR")
fi

START_NS=$(date +%s%N)
"$JAVA_BIN" -Xmx16g -jar "$TAIE_JAR" \
  -acp "$ROOT_DIR/benchmark/build/juliet-subset.jar" \
  -cp "$ROOT_DIR/benchmark/lib/servlet-api.jar" \
  -cp "$ROOT_DIR/benchmark/lib/commons-lang-2.5.jar" \
  -cp "$ROOT_DIR/benchmark/lib/commons-codec-1.5.jar" \
  -cp "$ROOT_DIR/benchmark/lib/javamail-1.4.4.jar" \
  -m juliet.bench.BenchDriverMain \
  -java 17 \
  "${JRE_ARGS[@]}" \
  --output-dir "$OUT_DIR" \
  -a "pta=cs:2-obj;only-app:true;implicit-entries:false;taint-config:$TAINT_CONFIG"
END_NS=$(date +%s%N)

ELAPSED_MS=$(( (END_NS - START_NS) / 1000000 ))
echo "$ELAPSED_MS" > "$OUT_DIR/elapsed_ms.txt"
echo "Tai-e finished in ${ELAPSED_MS} ms -> $OUT_DIR"
