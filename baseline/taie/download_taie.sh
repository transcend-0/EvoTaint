#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_JAR="${1:-$SCRIPT_DIR/tai-e-all.jar}"
TAIE_VERSION="0.5.4"
TAIE_URL="https://github.com/pascal-lab/Tai-e/releases/download/v${TAIE_VERSION}/tai-e-all-${TAIE_VERSION}.jar"
EXPECTED_SHA256="703d1750b66e8e621d628ac93b07a21315db795b3a1e2224001ad09190c1e4be"

verify_sha256() {
  local file="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    echo "${EXPECTED_SHA256}  ${file}" | sha256sum -c --status
  elif command -v shasum >/dev/null 2>&1; then
    echo "${EXPECTED_SHA256}  ${file}" | shasum -a 256 -c --status
  else
    return 0
  fi
}

if [[ -f "$TARGET_JAR" ]] && verify_sha256 "$TARGET_JAR"; then
  echo "Tai-e v${TAIE_VERSION} already present and verified: $TARGET_JAR"
  exit 0
fi

mkdir -p "$(dirname "$TARGET_JAR")"
TMP_JAR="${TARGET_JAR}.tmp.$$"
trap 'rm -f "$TMP_JAR"' EXIT

echo "Downloading Tai-e v${TAIE_VERSION} from ${TAIE_URL} ..."
if command -v curl >/dev/null 2>&1; then
  curl -fSL --retry 3 "$TAIE_URL" -o "$TMP_JAR"
elif command -v wget >/dev/null 2>&1; then
  wget -O "$TMP_JAR" "$TAIE_URL"
else
  echo "Error: neither curl nor wget is installed." >&2
  exit 1
fi

if ! verify_sha256 "$TMP_JAR"; then
  echo "Error: SHA-256 checksum mismatch for downloaded Tai-e JAR." >&2
  exit 1
fi

mv "$TMP_JAR" "$TARGET_JAR"
echo "Downloaded and verified Tai-e v${TAIE_VERSION} -> $TARGET_JAR"
