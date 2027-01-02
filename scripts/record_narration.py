"""Record the voice of the videos from their captions, without the internet.

Run it after changing a caption or a voice:
    docker compose run --rm --build narration

It keeps the recordings whose text did not change. Delete the list to record
everything again, for example with another voice.

It writes one file per caption and language in `frontend/public/voice`, and a
list with the length of each one and the text that it says. A test of the page
uses the list to notice a caption that nobody recorded again.
"""

import ast
import hashlib
import importlib
import json
import pathlib
import re
import subprocess
import tempfile
from typing import Protocol
import wave

# Load it by name: only the container of the recordings has it.
_PIPER = importlib.import_module("piper_tts")
_TEXTS = pathlib.Path("frontend/src/i18n")
_OUTPUT = pathlib.Path("frontend/public/voice")
_VOICES_FOLDER = pathlib.Path("/voices")
_VOICES = {"es": "es_ES-davefx-medium", "en": "en_US-joe-medium"}
# Leave a pause before the next scene, which starts after 5 seconds.
_MAX_SECONDS = 4.5
_BLOCK = re.compile(r"^  videoCaptions: \{\n(.*?)^  \},\n", re.M | re.S)
_STRING = r"""(?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")"""
_ENTRY = re.compile(rf"(\w+):\s*({_STRING}(?:\s*\+\s*{_STRING})*),")


class _Voice(Protocol):
    """Describe the part of a voice of Piper that this script uses."""

    def synthesize_wav(
        self, text: str, wav_file: wave.Wave_write, *, syn_config: object
    ) -> object:
        """Say a text.

        Args:
            text: What to say.
            wav_file: Where to write it.
            syn_config: How to say it.

        Returns:
            Nothing that this script needs.
        """


def _read_captions(language: str) -> dict[str, str]:
    """Read the captions of the videos from the texts of the page.

    Args:
        language: Code of the language.

    Returns:
        Text of each caption.

    Raises:
        ValueError: If the file does not have them where they are expected.
    """
    source = (_TEXTS / f"{language}.ts").read_text(encoding="utf-8")
    block = _BLOCK.search(source)
    if block is None:
        raise ValueError(f"There are no captions in {language}.ts")
    return {
        name: "".join(ast.literal_eval(s) for s in re.findall(_STRING, value))
        for name, value in _ENTRY.findall(block[1])
    }


def _speak(
    voice: _Voice, text: str, path: pathlib.Path, length: float
) -> float:
    """Say a text.

    Args:
        voice: Voice of Piper.
        text: What to say.
        path: File to write.
        length: How slowly to speak. The voice was made for 1.

    Returns:
        Seconds that it takes.
    """
    config = _PIPER.SynthesisConfig(length_scale=length)
    with wave.open(str(path), "wb") as recording:
        voice.synthesize_wav(text, recording, syn_config=config)
        return recording.getnframes() / recording.getframerate()


def _record(
    voice: _Voice, text: str, path: pathlib.Path
) -> dict[str, float | str]:
    """Record a caption as a small file with an even volume.

    Args:
        voice: Voice of Piper.
        text: What to say.
        path: File to write.

    Returns:
        Its seconds, and the mark of its text.
    """
    with tempfile.TemporaryDirectory() as folder:
        draft = pathlib.Path(folder) / "draft.wav"
        length = 1.0
        while (seconds := _speak(voice, text, draft, length)) > _MAX_SECONDS:
            length *= 0.95
        command = ["ffmpeg", "-v", "error", "-y", "-i", str(draft)]
        command += ["-af", "loudnorm=I=-18:TP=-2", "-ar", "24000", "-ac", "1"]
        command += ["-b:a", "48k", "-map_metadata", "-1", str(path)]
        subprocess.run(command, check=True)
    mark = hashlib.sha256(text.encode()).hexdigest()
    return {"seconds": round(seconds, 2), "text": mark}


def _read_recordings() -> dict[str, dict[str, dict[str, float | str]]]:
    """Read the list of what was recorded before.

    Returns:
        The recordings of each language, or nothing without a list.
    """
    path = _OUTPUT / "list.json"
    if not path.exists():
        return {}
    found: dict[str, dict[str, dict[str, float | str]]] = json.loads(
        path.read_text(encoding="utf-8")
    )
    return found


def main() -> None:
    """Record every caption that is new or has changed."""
    before = _read_recordings()
    recordings: dict[str, dict[str, dict[str, float | str]]] = {}
    for language, name in _VOICES.items():
        voice = _PIPER.PiperVoice.load(_VOICES_FOLDER / f"{name}.onnx")
        folder = _OUTPUT / language
        folder.mkdir(parents=True, exist_ok=True)
        captions = _read_captions(language)
        for old in folder.glob("*.mp3"):
            if old.stem not in captions:
                old.unlink()
        recordings[language] = {}
        for caption, text in captions.items():
            path = folder / f"{caption}.mp3"
            kept = before.get(language, {}).get(caption)
            mark = hashlib.sha256(text.encode()).hexdigest()
            if kept is None or kept["text"] != mark or not path.exists():
                kept = _record(voice, text, path)
            recordings[language][caption] = kept
    content = json.dumps(recordings, indent=2) + "\n"
    (_OUTPUT / "list.json").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
