#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="$ROOT_DIR/build/bin"
mkdir -p "$OUT_DIR"

build_one() {
  local arch="$1"
  swiftc -O -target "${arch}-apple-macos13.0" \
    -framework Foundation -framework Speech -framework AVFoundation \
    "$ROOT_DIR/voice-helper-mac.swift" -o "$OUT_DIR/voice-helper-mac-$arch"
}

case "${1:-current}" in
  universal)
    build_one arm64
    build_one x86_64
    lipo -create "$OUT_DIR/voice-helper-mac-arm64" "$OUT_DIR/voice-helper-mac-x86_64" -output "$OUT_DIR/voice-helper-mac"
    rm -f "$OUT_DIR/voice-helper-mac-arm64" "$OUT_DIR/voice-helper-mac-x86_64"
    ;;
  arm64)
    build_one arm64
    mv -f "$OUT_DIR/voice-helper-mac-arm64" "$OUT_DIR/voice-helper-mac"
    ;;
  x64|x86_64)
    build_one x86_64
    mv -f "$OUT_DIR/voice-helper-mac-x86_64" "$OUT_DIR/voice-helper-mac"
    ;;
  current)
    arch="$(uname -m)"
    [[ "$arch" == "x86_64" || "$arch" == "arm64" ]] || { echo "不支持的 macOS 架构：$arch" >&2; exit 2; }
    build_one "$arch"
    mv -f "$OUT_DIR/voice-helper-mac-$arch" "$OUT_DIR/voice-helper-mac"
    ;;
  *)
    echo "用法：$0 [current|arm64|x64|x86_64|universal]" >&2
    exit 2
    ;;
esac

chmod +x "$OUT_DIR/voice-helper-mac"
echo "已生成：$OUT_DIR/voice-helper-mac"
