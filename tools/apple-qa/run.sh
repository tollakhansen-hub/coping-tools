#!/usr/bin/env bash
set -uo pipefail
out="$PWD/apple-qa-results"
mkdir -p "$out/mac" "$out/ios"
python3 -m http.server 8765 --bind 127.0.0.1 > "$out/server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
for attempt in {1..10}; do
  curl -fsS http://127.0.0.1:8765/sitemap.xml -o /dev/null && break
  sleep 1
done
sw_vers
xcodebuild -version
xcrun simctl list devices available
id="$(xcrun simctl list devices booted -j | python3 -c 'import json,sys;print(next((d["udid"] for ds in json.load(sys.stdin)["devices"].values() for d in ds if d["state"]=="Booted" and "iPhone" in d["name"]),""))')"
if [ -z "$id" ]; then
  id="$(xcrun simctl list devices available -j | python3 -c 'import json,sys;j=json.load(sys.stdin)["devices"]; print(next((d["udid"] for runtime in sorted(j,reverse=True) if "iOS" in runtime for d in j[runtime] if "iPhone" in d["name"]),""))')"
fi
if [ -n "$id" ]; then
  xcrun simctl boot "$id" || true
fi

(
  sudo safaridriver --enable
  safaridriver -p 4444 > "$out/mac/driver.log" 2>&1 &
  driver=$!
  trap 'kill "$driver" 2>/dev/null || true' EXIT
  for try in {1..10}; do
    if curl -fsS http://127.0.0.1:4444/status; then break; fi
    sleep 1
  done
  python3 tools/apple-qa/safari.py "$out/mac"
) > "$out/mac/safari.log" 2>&1 &
safari=$!

(
  swiftc -parse-as-library tools/apple-qa/probe.swift -o "$RUNNER_TEMP/apple-print-mac" &&
  python3 -c 'import subprocess,sys; subprocess.run(sys.argv[1:],check=True,timeout=165)' "$RUNNER_TEMP/apple-print-mac" "$out/mac"
) > "$out/mac/webkit.log" 2>&1 &
mac=$!

if [ -n "$id" ]; then
(
  set -e
  xcrun simctl bootstatus "$id" -b
  sdk="$(xcrun --sdk iphonesimulator --show-sdk-path)"
  arch="$(uname -m)"
  app="$RUNNER_TEMP/ApplePrint.app"
  mkdir -p "$app"
  cat > "$app/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>tools.coping.PrintQA</string>
<key>CFBundleName</key><string>Print QA</string>
<key>CFBundleExecutable</key><string>ApplePrint</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>MinimumOSVersion</key><string>17.0</string>
<key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/><key>NSAllowsArbitraryLoadsInWebContent</key><true/></dict>
<key>UIDeviceFamily</key><array><integer>1</integer></array>
<key>UILaunchScreen</key><dict/>
</dict></plist>
PLIST
  xcrun --sdk iphonesimulator swiftc -parse-as-library -sdk "$sdk" -target "$arch-apple-ios17.0-simulator" tools/apple-qa/probe.swift -o "$app/ApplePrint"
  codesign --force --sign - "$app"
  xcrun simctl openurl "$id" http://127.0.0.1:8765/es/body-wont-settle/
  sleep 7
  xcrun simctl io "$id" screenshot "$out/ios/mobile-safari.png"
  xcrun simctl install "$id" "$app"
  xcrun simctl launch "$id" tools.coping.PrintQA
  docs="$(xcrun simctl get_app_container "$id" tools.coping.PrintQA data)/Documents"
  for try in {1..110}; do
    [ -f "$docs/outcomes.txt" ] && break
    sleep 2
  done
  cp -R "$docs/." "$out/ios/"
  test -f "$out/ios/outcomes.txt"
) > "$out/ios/run.log" 2>&1 &
ios=$!
fi

wait "$safari"; mac_safari=$?
wait "$mac"; mac_webkit=$?
ios_webkit=1
if [ -n "${ios:-}" ]; then wait "$ios"; ios_webkit=$?; fi
for f in "$out"/*/*.log "$out"/*/outcomes.txt "$out"/mac/safari.json; do
  test -f "$f" && { echo "$f"; tail -70 "$f"; }
done
printf 'macOS Safari: %s\nmacOS WKWebView: %s\niOS Simulator WKWebView: %s\n' "$mac_safari" "$mac_webkit" "$ios_webkit"
ls -R "$out"
