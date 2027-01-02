# Voices of the videos

A program says the captions of the videos on our own computer, once. The page
only has the audio files, in `frontend/public/voice`. No text is sent anywhere.

| Language | Voice | License of the recordings | Card of the voice |
|---|---|---|---|
| Spanish, from Spain | `es_ES-davefx-medium` | [CC0](https://github.com/OHF-Voice/voice-datasets), `es_ES/dave` | [Card](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/davefx/medium/MODEL_CARD) |
| English, from the United States | `en_US-joe-medium` | [CC0](https://github.com/OHF-Voice/voice-datasets), `en_US/joe` | [Card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/joe/medium/MODEL_CARD) |

Read on 2026-12-31 at each source:

- **Recordings.** Nabu Casa collected them to make voices for Home Assistant,
  and gives them under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/),
  which allows publishing and selling without attribution. It asks, without
  requiring it, to cite the repository: this page does.
- **First model.** Both voices started from
  [`nl_BE-rdh-medium`](https://huggingface.co/rhasspy/piper-voices/blob/main/nl/nl_BE/rdh/medium/MODEL_CARD),
  whose [recordings](https://github.com/r-dh/dutch-vl-tts) are CC0 too.
- **Models.** The [collection](https://huggingface.co/rhasspy/piper-voices) is
  under the MIT license. The models are not in this repository nor in the page.
- **Program.** [Piper](https://github.com/OHF-voice/piper1-gpl) 1.9.3 is under
  the GPL 3. We only run it to make the audio, and we do not distribute it.

They are not voices of famous people, nor copies made without permission: their
owners gave the recordings for this use.

## Voices that were left out

| Voice | Reason |
|---|---|
| `es_MX-ald` | Its recordings are free to use, but nothing says that the speaker agreed |
| `es_AR-daniela` | Its license asks to share under the same one, and its first model has restricted recordings |
| `es_ES-sharvard` | It requires attribution |
| Kokoro | It was trained in part with audio of closed programs of other companies |

## Record again

Do it after changing a caption in `es.ts` or `en.ts`, or a voice in
`scripts/record_narration.py` and `scripts/narration`:

```sh
docker compose run --rm --build narration
```

It keeps the recordings whose text did not change. To change a voice, delete
`frontend/public/voice/list.json` first.

A test of the page fails if a caption is not the one that was recorded.
