# Which transcription model?

This setup uses [Cohere Transcribe 2](https://huggingface.co/mlx-community/cohere-transcribe-2.0-8bit). These are the
tests behind that choice, run in December 2026 on an M4 Pro Mac mini with 24 GB of memory.

- **Cohere** has few errors in Chinese, is fast, and got mixed Chinese and English right.
- **Qwen3-ASR** has slightly fewer errors in Chinese, but takes about twice as long and twice the memory.
- **The two live models** aren't reliable enough. Voxtral is the better one, but it sometimes writes English for Chinese
  speech. Without a live model, words don't appear while you are still talking, and `/v1/realtime`
  doesn't work.

## Chinese

Characters wrong, lower is better. The clean clips are 80 recordings from the
[FLEURS](https://huggingface.co/datasets/google/fleurs) Mandarin dev set. The last two columns are the first 40 of them,
without and with added noise (5 dB signal-to-noise).

| Model | 80 clean | 40 clean | Same 40, noisy |
|---|---|---|---|
| Qwen3-ASR 1.7B, 8-bit | 2.2% | 2.5% | 2.5% |
| **Cohere Transcribe 2, 8-bit** | 3.2% | 3.4% | 3.9% |
| SenseVoice Small | 3.3% | 3.1% | 4.2% |
| Whisper large-v3-turbo | 4.3% | 4.4% | 7.5% |
| Voxtral Mini 4B Realtime, 4-bit, live | 5.0% | 6.0% | 14.0% |
| Cohere Transcribe 2 Nano, 8-bit | 5.2% | 4.1% | 6.8% |
| Nemotron 3.5 ASR Streaming 0.6B, 8-bit, live | 12.1% | 11.6% | 17.6% |
| faster-whisper base, on the CPU | 16.6% | 15.4% | 25.8% |

Punctuation, traditional or simplified characters, how numbers are written and text in brackets don't count.

Voxtral's errors are uneven. It got 37 of the 80 clean clips fully right (Cohere: 47, Nemotron: 11), but failed completely
on 3 of all 120: two came out as unrelated English and one came out empty. It also left out punctuation in most clips.

## Speed and memory

| Model | Typical clip | Slowest clip | Long English recording | Peak GPU memory | Text from noise or silence |
|---|---|---|---|---|---|
| Qwen3-ASR 1.7B, 8-bit | 0.39 s | 0.95 s | 20x real time | 5.8 GB | 0 of 6 |
| **Cohere Transcribe 2, 8-bit** | 0.21 s | 0.51 s | 55x | 2.8 GB | 0 of 6 |
| SenseVoice Small | 0.03 s | 0.25 s | 144x | 4.2 GB | 6 of 6 |
| Whisper large-v3-turbo | 1.05 s | 1.21 s | 19x | 2.6 GB | 6 of 6 |
| Cohere Transcribe 2 Nano, 8-bit | 0.07 s | 0.18 s | 155x | 0.8 GB | 0 of 6 |
| faster-whisper base, on the CPU | 0.51 s | 3.05 s | 49x | none | 1 of 6 |

The last column counts clips without speech for which the model still returned something. The live models weren't
measured this way.

## Chinese mixed with English

Three sentences, spoken by Ming 3.0:

| Model | Sentences with every word right |
|---|---|
| Cohere Transcribe 2, 8-bit | 3 of 3 |
| Qwen3-ASR 1.7B, 8-bit | 3 of 3 |
| Voxtral Mini 4B Realtime, 4-bit, live | 2 of 3 |
| Nemotron 3.5 ASR Streaming 0.6B, 8-bit, live | 0 of 3 |

For "你的 pull request 已经合并了，GitHub Actions 全部通过，要不要我现在 deploy 到 production？":

- Cohere: 你的 pull request已经合并了,GitHub Actions全部通过,要不要我现在deploy到production?
- Nemotron: 你的波st以及合并了 GitHub Action 全部通过, 要不要我现在 Deploy 的 Production。
- Voxtral: The pull request is already completed. GitHub actions are done. Do I have to deploy the production?

Voxtral translated that sentence instead of writing it down, and got the meaning wrong. It did so both times it heard it.

All four got every word right in two English sentences, also spoken by Ming.

## Live models

Both ran through `/v1/realtime` in mlx-audio at
[`33c69cd`](https://github.com/Neywa-Labs/mlx-audio/commit/33c69cd1eee5a9bdd6cc4673dd7a86b715f00cae), with audio sent at
speaking speed.

| Model | Final text after the audio ends | Download |
|---|---|---|
| Nemotron 3.5 ASR Streaming 0.6B, 8-bit | under 0.1 s | 0.7 GB |
| Voxtral Mini 4B Realtime, 4-bit | 0.7 to 0.8 s | 3.1 GB |

Voxtral keeps up with speech, but only just: it works at about 1.6x real time.

## Limits of these tests

- The Chinese clips are single sentences read aloud, not conversation.
- The mixed and English sentences are few and computer-generated. Real voices may do worse.
- Nemotron detected the language by itself. The server doesn't pass it one.
