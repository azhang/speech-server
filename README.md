# speech-server

Speech to text, text to speech and transcripts with speaker labels, running on a Mac with Apple silicon.

It is a small setup around [mlx-audio](https://github.com/Neywa-Labs/mlx-audio), which does the real work:

- `install.sh` runs mlx-audio's server at every login. The server has OpenAI's audio API.
- `transcribe` turns a recording into a transcript that shows who said what.

## Install

You need [uv](https://docs.astral.sh/uv/) and ffmpeg (`brew install uv ffmpeg`), and about 4.4 GB for the models.

```bash
git clone https://github.com/azhang/speech-server
cd speech-server
./install.sh
```

The server listens on `http://127.0.0.1:8010`. To use it from other computers, give an address of this Mac and,
if you like, a port: `./install.sh 100.64.0.1 8010`. **The server has no password**, so only use an address where you
trust everyone who can reach it, such as a Tailscale address.

To remove it:

```bash
launchctl bootout gui/$(id -u)/local.mlx-audio
rm ~/Library/LaunchAgents/local.mlx-audio.plist
```

## Transcripts with speaker labels

```bash
./transcribe 2 < call.m4a > call.txt
```

The number is how many people talk. Leave it out if you don't know, but then one person can end up as two speakers.
From another computer: `ssh your-mac speech-server/transcribe 2 < call.m4a > call.txt`.

```
[0:23] Speaker 1: No, not yet.

[0:24] Speaker 2: I would call them first. They were quick, and they cleaned up afterwards.
```

[Cohere Transcribe 2](https://huggingface.co/mlx-community/cohere-transcribe-2.0-8bit) writes the words and their
times, [Nemotron 3 Diarization](https://huggingface.co/mlx-community/Nemotron-3-Diarization) says who speaks when, and
each word goes to whoever is most active while it is said. An hour of audio takes about a minute and a half on an
M4 Pro.

Limits:

- Speakers get numbers, not names, and there can be at most 8.
- Where people talk over each other, a word or two can go to the wrong person.
- Languages: Arabic, Chinese, Dutch, English, French, German, Greek, Italian, Japanese, Korean, Polish, Portuguese,
  Spanish and Vietnamese.

mlx-audio has other ways to do this: an
[example with Nemotron or Parakeet](https://github.com/Neywa-Labs/mlx-audio/blob/main/examples/nemotron_diarization_asr.py),
and two models that label speakers by themselves, VibeVoice-ASR and MOSS-Transcribe-Diarize. This script is for using
Cohere's model.

## API

```bash
curl http://127.0.0.1:8010/v1/audio/transcriptions -F file=@memo.m4a \
  -F model=mlx-community/cohere-transcribe-2.0-8bit -F response_format=text

curl http://127.0.0.1:8010/v1/audio/speech -H 'Content-Type: application/json' -o hello.mp3 \
  -d '{"model": "mlx-community/Ming-3.0-tts-0.5B-8bit", "input": "Hello there.", "voice": "UK_Charlotte"}'
```

The server works offline, so download a model before you use it: `.venv/bin/hf download <model>`.

mlx-audio comes from [a fork](https://github.com/azhang/mlx-audio/tree/ming-streaming) with one extra change, which
lets Ming 3.0 start playing speech sooner. It is
[offered upstream](https://github.com/Neywa-Labs/mlx-audio/pull/1411).

## Development

```bash
uv run pytest
uv run ruff check
```
