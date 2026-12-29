#!/bin/sh
# Installs the speech server and starts it now and at every login.
# Usage: ./install.sh [address] [port]
# The server has no password, so only use an address that you trust everyone on, such as a Tailscale address.
set -eu
cd "$(dirname "$0")"
dir=$(pwd)
host=${1:-127.0.0.1}
port=${2:-8010}
url="http://$host:$port"
label=local.mlx-audio
plist="$HOME/Library/LaunchAgents/$label.plist"
export PATH="/opt/homebrew/bin:$PATH"

for tool in uv ffmpeg; do
  command -v "$tool" >/dev/null || { echo "Missing $tool: brew install $tool" >&2; exit 1; }
done

uv sync --no-dev --frozen
for model in cohere-transcribe-2.0-8bit Nemotron-3-Diarization Ming-3.0-tts-0.5B-8bit; do
  .venv/bin/hf download "mlx-community/$model" >/dev/null
done

mkdir -p logs "$HOME/Library/LaunchAgents"
echo "SPEECH_SERVER=$url" > .env

# Clients that keep their connection open skip a new handshake, hence the long keep-alive.
cat > "$plist" <<X
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$label</string>
  <key>ProgramArguments</key>
  <array>
    <string>$dir/.venv/bin/uvicorn</string><string>mlx_audio.server:app</string>
    <string>--host</string><string>$host</string>
    <string>--port</string><string>$port</string>
    <string>--loop</string><string>asyncio</string>
    <string>--timeout-keep-alive</string><string>130</string>
  </array>
  <key>WorkingDirectory</key><string>$dir</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/bin:/bin</string>
    <key>HF_HUB_OFFLINE</key><string>1</string>
    <key>MLX_AUDIO_ALLOWED_ORIGINS</key><string>$url</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>10</integer>
  <key>StandardOutPath</key><string>$dir/logs/server.log</string>
  <key>StandardErrorPath</key><string>$dir/logs/server.log</string>
</dict>
</plist>
X
plutil -lint -s "$plist"

launchctl bootout "gui/$(id -u)/$label" 2>/dev/null || true
for _ in $(seq 20); do
  launchctl print "gui/$(id -u)/$label" >/dev/null 2>&1 || break
  sleep 0.5
done
launchctl bootstrap "gui/$(id -u)" "$plist"

for _ in $(seq 60); do
  if curl -s -m 2 -o /dev/null "$url/v1/models"; then
    echo "The speech server is running at $url"
    exit 0
  fi
  sleep 1
done
echo "The speech server didn't start. See $dir/logs/server.log" >&2
exit 1
