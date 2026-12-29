"""Turn a recording into a transcript with speaker labels. Run it through ./transcribe.

The speech server writes down the words and their times, Nemotron 3 Diarization says who speaks when,
and each word goes to whoever is most active while it is said.
"""

import json
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SERVER = os.environ.get("SPEECH_SERVER", "http://127.0.0.1:8010") + "/v1/audio/transcriptions"
STT_MODEL = "mlx-community/cohere-transcribe-2.0-8bit"
SPEAKER_MODEL = "mlx-community/Nemotron-3-Diarization"


def timed_pieces(segment: dict) -> list[tuple[str, float, float]]:
    """Cut a segment's text at its timed words. The pieces always add up to the whole text."""
    text, spots, pos = segment["text"], [], 0
    for word in segment.get("words") or []:
        at = text.find(word["word"], pos)
        if at >= 0:
            spots.append((at, word["start"], word["end"]))
            pos = at + len(word["word"])
    if not spots:
        return [(text, segment["start"], segment["end"])]
    edges = [0, *(at for at, _, _ in spots[1:]), len(text)]
    return [(text[a:b], start, end) for a, b, (_, start, end) in zip(edges, edges[1:], spots)]


def turns(segments: list[dict], probs: np.ndarray, frame: float) -> list[tuple[float, int, str]]:
    """Group words into (start, speaker, text). `probs` is frames x speakers, `frame` is seconds per frame."""
    result, numbers, current = [], {}, None
    for segment in segments:
        for i, (text, start, end) in enumerate(timed_pieces(segment)):
            first = min(int(start / frame), len(probs) - 1)
            activity = probs[first : max(int(end / frame), first + 1)].mean(axis=0)
            if current is None or activity.max() >= 0.5:  # nobody clearly speaking: stay with the last speaker
                current = int(activity.argmax())
            number = numbers.setdefault(current, len(numbers) + 1)
            if result and result[-1][1] == number:
                result[-1][2] += (" " if i == 0 else "") + text
            else:
                result.append([start, number, text])
    return [(start, number, text.strip()) for start, number, text in result if text.strip()]


def merge_extra(probs: np.ndarray, people: int) -> np.ndarray:
    """Fold the least active voices into the voice the model mixes them up with most."""
    probs = probs.copy()
    while (active := probs >= 0.5).any(axis=0).sum() > people:
        seconds = active.sum(axis=0)
        extra = min((i for i in range(len(seconds)) if seconds[i]), key=lambda i: seconds[i])
        confusion = probs[active[:, extra] & (active.sum(axis=1) == 1)].sum(axis=0)
        confusion[seconds == 0] = confusion[extra] = -1
        into = int(confusion.argmax())
        probs[:, into] = probs[:, [into, extra]].max(axis=1)
        probs[:, extra] = 0
    return probs


def main() -> None:
    people = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if people is not None and people < 1:
        sys.exit("The number of people must be at least 1.")

    os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
    from mlx_audio.vad import load

    with tempfile.TemporaryDirectory() as folder:
        source, wav = f"{folder}/in", f"{folder}/audio.wav"
        with open(source, "wb") as f:
            f.write(sys.stdin.buffer.read())
        subprocess.run(["ffmpeg", "-v", "error", "-i", source, "-ac", "1", "-ar", "16000", wav], check=True)
        fields = [f"file=@{wav}", f"model={STT_MODEL}", "response_format=verbose_json", "word_timestamps=true"]
        reply = subprocess.run(
            ["curl", "-sS", "--fail-with-body", SERVER, *(x for field in fields for x in ("-F", field))],
            stdout=subprocess.PIPE,
            check=False,
        )
        if reply.returncode:
            sys.exit(f"The speech server failed: {reply.stdout.decode()[:500]}")
        transcript = json.loads(reply.stdout)
        if transcript.get("alignment_error") or transcript.get("unaligned_words"):
            print("Some words had no exact time, so their speaker may be wrong.", file=sys.stderr)
        with wave.open(wav) as w:
            seconds = w.getnframes() / w.getframerate()
        probs = np.array(load(SPEAKER_MODEL, strict=True).generate(wav).speaker_probs)

    if people:
        probs = merge_extra(probs, people)
    for start, number, text in turns(transcript["segments"], probs, seconds / len(probs)):
        print(f"[{int(start) // 60}:{int(start) % 60:02}] Speaker {number}: {text}\n")


if __name__ == "__main__":
    main()
