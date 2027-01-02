"""Record the sounds and the music of the game from the notes written here.

Run it after changing a note:
    docker compose run --rm --build sounds

Every sound is computed: there are no samples of anybody. The notes are made
for this game: do not copy a melody or a sound from anywhere. It writes one file
per sound in `frontend/public/sound`. The page lists the same names, and the
length of the music, in `frontend/src/services/recordings.ts`.
"""

from collections.abc import Callable
from collections.abc import Sequence
import pathlib
import subprocess
import tempfile
import wave

import numpy as np
import numpy.typing as npt

type _Sound = npt.NDArray[np.float64]
# Play a note: takes its frequency in hertz and its seconds.
type _Instrument = Callable[[float, float], _Sound]

_OUTPUT = pathlib.Path("frontend/public/sound")
_RATE = 44100
_BEATS_PER_BAR = 4
_BARS = 8
# Repeat the start of the music, so that the page can cut a loop anywhere.
_EXTRA_SECONDS = 2
_TONES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
_A4_HZ = 440
_A4_KEY = 69
_KEYS = 12
_MAX_HZ = 9000
_ROOM_SECONDS = 0.7
# Leave out most of what the speaker of a phone cannot play.
_LOWEST_HZ = 30
_LOW_HZ = 150
# Cut each sound when it gets softer than this.
_SILENCE = 0.002
_RANDOM = np.random.default_rng(7)


def _compute_hertz(note: str) -> float:
    """Compute the frequency of a note.

    Args:
        note: Its letter and its octave, such as `a4`.

    Returns:
        The frequency.
    """
    key = _TONES[note[0]] + _KEYS * (int(note[1]) + 1)
    return float(_A4_HZ * 2 ** ((key - _A4_KEY) / _KEYS))


def _count_time(seconds: float) -> _Sound:
    """List the moment of each sample.

    Args:
        seconds: Length of the sound.

    Returns:
        The moments, in seconds.
    """
    return np.arange(int(seconds * _RATE)) / _RATE


def _soften(sound: _Sound, attack: float, release: float = 0.03) -> _Sound:
    """Open and close a sound without a click.

    Args:
        sound: The sound.
        attack: Seconds that it takes to open.
        release: Seconds that it takes to close.

    Returns:
        The sound with soft ends.
    """
    opening = min(len(sound), int(attack * _RATE))
    closing = min(len(sound), int(release * _RATE))
    envelope = np.ones(len(sound))
    envelope[:opening] = np.sin(np.linspace(0, np.pi / 2, opening)) ** 2
    envelope[-closing:] *= np.cos(np.linspace(0, np.pi / 2, closing)) ** 2
    return sound * envelope


def _filter(sound: _Sound, low: float, high: float) -> _Sound:
    """Keep the middle of a sound.

    Args:
        sound: The sound.
        low: Weaken what is under this frequency.
        high: Weaken what is over this frequency.

    Returns:
        The rest of the sound.
    """
    hertz = np.fft.rfftfreq(len(sound), 1 / _RATE)
    gain = (hertz / low) ** 2 / (1 + (hertz / low) ** 2)
    gain /= 1 + (hertz / high) ** 4
    return np.fft.irfft(np.fft.rfft(sound) * gain, len(sound))


def _play_marimba(hertz: float, _seconds: float) -> _Sound:
    """Play a wooden bar, whose high tones fade first.

    Args:
        hertz: Frequency of the note.
        _seconds: Length of the note. Not used.

    Returns:
        The sound.
    """
    time = _count_time(0.9)
    bar = np.zeros(len(time))
    for ratio, gain, decay in ((1, 1, 0.28), (3.93, 0.22, 0.07)):
        if hertz * ratio < _MAX_HZ:
            tone = np.sin(2 * np.pi * hertz * ratio * time)
            bar += gain * tone * np.exp(-time / decay)
    return _soften(bar, 0.003, 0.05)


def _play_console(hertz: float, seconds: float) -> _Sound:
    """Play an old console with its edges rounded.

    Args:
        hertz: Frequency of the note.
        seconds: Length of the note.

    Returns:
        The sound.
    """
    time = _count_time(seconds + 0.12)
    tones = [
        np.sin(2 * np.pi * hertz * k * time) / k**1.8
        for k in (1, 3, 5)
        if hertz * k < _MAX_HZ
    ]
    return _soften(np.sum(tones, axis=0) * np.exp(-time / 0.5), 0.005, 0.1)


def _play_bass(hertz: float, seconds: float) -> _Sound:
    """Play a round bass that a small speaker can still show.

    Args:
        hertz: Frequency of the note.
        seconds: Length of the note.

    Returns:
        The sound.
    """
    time = _count_time(seconds + 0.08)
    angle = 2 * np.pi * hertz * time
    sound = np.sin(angle) + 0.35 * np.sin(2 * angle) * np.exp(-time / 0.3)
    sound += 0.1 * np.sin(3 * angle) * np.exp(-time / 0.15)
    return _soften(sound * np.exp(-time / 1.1), 0.008, 0.08)


def _play_bubble(hertz: float, _seconds: float) -> _Sound:
    """Play a bubble: a short tone that rises.

    Args:
        hertz: Frequency of the note.
        _seconds: Length of the note. Not used.

    Returns:
        The sound.
    """
    length = 0.16
    time = _count_time(length)
    angle = 2 * np.pi * hertz * time * (1 + 0.35 * time / length)
    return _soften(np.sin(angle) * np.exp(-time / 0.045), 0.004)


def _play_drum(_hertz: float, _seconds: float) -> _Sound:
    """Play a soft bass drum, whose tone falls.

    Args:
        _hertz: Frequency of the note. Not used.
        _seconds: Length of the note. Not used.

    Returns:
        The sound.
    """
    time = _count_time(0.35)
    fall = 50 * 0.035 * (1 - np.exp(-time / 0.035))
    angle = 2 * np.pi * (48 * time + fall)
    return _soften(np.sin(angle) * np.exp(-time / 0.11), 0.003)


def _make_noise(
    length: float, decay: float, low: float, high: float, attack: float
) -> _Sound:
    """Make a short noise.

    Args:
        length: Its seconds.
        decay: Seconds that it takes to fade.
        low: Its lowest frequency, more or less.
        high: Its highest frequency, more or less.
        attack: Seconds that it takes to open.

    Returns:
        The noise.
    """
    time = _count_time(length)
    noise = _filter(_RANDOM.standard_normal(len(time)), low, high)
    return _soften(noise / np.abs(noise).max() * np.exp(-time / decay), attack)


def _play_brush(_hertz: float, _seconds: float) -> _Sound:
    """Play a brush on a drum.

    Args:
        _hertz: Frequency of the note. Not used.
        _seconds: Length of the note. Not used.

    Returns:
        The sound.
    """
    return _make_noise(0.3, 0.07, 700, 3000, 0.008)


def _play_shaker(_hertz: float, _seconds: float) -> _Sound:
    """Play a shaker.

    Args:
        _hertz: Frequency of the note. Not used.
        _seconds: Length of the note. Not used.

    Returns:
        The sound.
    """
    return _make_noise(0.12, 0.03, 3500, 7500, 0.012)


class _Mix:
    """Mix sounds in a room, in two channels."""

    def __init__(self, seconds: float, *, is_loop: bool) -> None:
        """Create a silence.

        Args:
            seconds: Its length.
            is_loop: Whether what goes past the end returns to the start.
        """
        self._is_loop = is_loop
        self._size = round(seconds * _RATE)
        self._dry = np.zeros((self._size, 2))
        self._wet = np.zeros((self._size, 2))

    def add(
        self,
        sound: _Sound,
        at: float,
        gain: float,
        *,
        side: float = 0,
        echo: float = 0.3,
    ) -> None:
        """Add a sound.

        Args:
            sound: The sound.
            at: Second where it starts.
            gain: Its volume.
            side: Where it is, from -1 on the left to 1 on the right.
            echo: How much of it the room returns.
        """
        places = round(at * _RATE) + np.arange(len(sound))
        if self._is_loop:
            places %= self._size
        else:
            sound = sound[places < self._size]
            places = places[places < self._size]
        angle = (side + 1) * np.pi / 4
        both = np.outer(sound, (np.cos(angle), np.sin(angle))) * gain
        np.add.at(self._dry, places, both)
        np.add.at(self._wet, places, both * echo)

    def render(self) -> _Sound:
        """Add the room, and soften what would be harsh.

        Returns:
            The two channels.
        """
        time = _count_time(_ROOM_SECONDS * 2.5)
        size = self._size if self._is_loop else self._size + len(time)
        hertz = np.fft.rfftfreq(self._size, 1 / _RATE)
        gain = np.where(hertz > _LOW_HZ, 1, 0.55) * (hertz > _LOWEST_HZ)
        gain /= 1 + (hertz / 6500) ** 4
        channels = []
        for side in range(2):
            room = _filter(_RANDOM.standard_normal(len(time)), 200, 3800)
            room *= np.exp(-time * 2.3 / _ROOM_SECONDS)
            room *= np.minimum(time / 0.012, 1)
            room /= np.sqrt(np.sum(room**2))
            wet = np.fft.rfft(self._wet[:, side], size)
            echo = np.fft.irfft(wet * np.fft.rfft(room, size), size)
            sound = self._dry[:, side] + echo[: self._size]
            soft = np.fft.irfft(np.fft.rfft(sound) * gain, self._size)
            channels.append(soft)
        return np.stack(channels, axis=1)


def _add_line(
    mix: _Mix,
    instrument: _Instrument,
    beat: float,
    line: str,
    gain: float,
    *,
    side: float = 0,
    echo: float = 0.3,
) -> None:
    """Add a melody.

    Args:
        mix: Where to add it.
        instrument: What plays it.
        beat: Seconds of a beat.
        line: Each note and its beats, such as `c5:1 r:.5`. An `r` is a rest.
        gain: Its volume.
        side: Where it is, from -1 to 1.
        echo: How much of it the room returns.
    """
    at = 0.0
    for word in line.split():
        note, length = word.split(":")
        beats = float(length)
        if note != "r":
            sound = instrument(_compute_hertz(note), beats * beat)
            # Play like a person: never twice exactly the same.
            late = _RANDOM.uniform(0, 0.012)
            touch = gain * _RANDOM.uniform(0.88, 1)
            mix.add(sound, at * beat + late, touch, side=side, echo=echo)
        at += beats


def _add_rhythm(
    mix: _Mix,
    instrument: _Instrument,
    beat: float,
    hits: Sequence[float],
    gain: float,
    side: float = 0,
) -> None:
    """Add the same hits to every bar.

    Args:
        mix: Where to add them.
        instrument: What plays them.
        beat: Seconds of a beat.
        hits: Beats of the bar where it sounds.
        gain: Their volume.
        side: Where they are, from -1 to 1.
    """
    for bar in range(_BARS):
        for hit in hits:
            at = (bar * _BEATS_PER_BAR + hit) * beat
            touch = gain * _RANDOM.uniform(0.8, 1)
            mix.add(instrument(0, 0), at, touch, side=side, echo=0.15)


def _measure_volume(sound: _Sound) -> float:
    """Measure how loud a sound is in a phone, which has no deep tones.

    Args:
        sound: The two channels.

    Returns:
        The volume, in decibels.
    """
    heard = _filter(sound.mean(axis=1), 250, 8000)
    return float(10 * np.log10(np.mean(heard**2)))


def _save(name: str, sound: _Sound, *options: str) -> None:
    """Save a sound as a small file.

    Args:
        name: Its name.
        sound: The two channels.
        *options: How to compress it.
    """
    with tempfile.TemporaryDirectory() as folder:
        draft = pathlib.Path(folder) / "draft.wav"
        with wave.open(str(draft), "wb") as recording:
            recording.setnchannels(2)
            recording.setsampwidth(2)
            recording.setframerate(_RATE)
            samples = np.clip(sound, -0.98, 0.98) * 32767
            recording.writeframes(samples.astype("<i2").tobytes())
        command = ["ffmpeg", "-v", "error", "-y", "-i", str(draft), *options]
        command += ["-map_metadata", "-1", str(_OUTPUT / f"{name}.mp3")]
        subprocess.run(command, check=True)


def _save_music(name: str, mix: _Mix, volume: float) -> None:
    """Save a piece of music that repeats.

    Args:
        name: Its name.
        mix: The music.
        volume: How loud it is, in decibels.
    """
    sound = mix.render()
    sound *= 10 ** ((volume - _measure_volume(sound)) / 20)
    extra = sound[: _EXTRA_SECONDS * _RATE]
    _save(name, np.concatenate([sound, extra]), "-b:a", "128k")


def _record_calm() -> None:
    """Record the music of the waiting room and of the map."""
    beat = 60 / 112
    mix = _Mix(_BARS * _BEATS_PER_BAR * beat, is_loop=True)
    chords = ["c4 e4 g4", "a3 c4 e4", "f3 a3 c4", "g3 b3 d4"]
    chords += [*chords[:2], "d4 f4 a4", chords[3]]
    notes = [chord.split() for chord in chords]
    line = " ".join(f"{x}:.5 {z}:.5 {y}:.5 {z}:.5 " * 2 for x, y, z in notes)
    _add_line(mix, _play_console, beat, line, 0.055, side=-0.25, echo=0.2)
    roots = ["c3 g2", "a2 e2", "f2 c3", "g2 d3"]
    roots += [*roots[:2], "d2 a2", roots[3]]
    pairs = [root.split() for root in roots]
    line = " ".join(f"{x}:1.5 {x}:.5 {y}:1 {x}:1" for x, y in pairs)
    _add_line(mix, _play_bass, beat, line, 0.24, echo=0.05)
    line = (
        "e5:1 g5:.5 e5:.5 d5:1 c5:1 r:1 c5:.5 d5:.5 e5:2 "
        "a5:1 g5:.5 e5:.5 c5:1 d5:1 d5:1.5 b4:.5 g4:2 "
        "g5:1 e5:.5 g5:.5 c6:1 g5:1 r:1 e5:.5 g5:.5 a5:2 "
        "f5:1 a5:.5 f5:.5 d5:1 e5:1 d5:2 r:2"
    )
    _add_line(mix, _play_marimba, beat, line, 0.17, side=0.2)
    _add_rhythm(mix, _play_drum, beat, (0, 2), 0.28)
    _add_rhythm(mix, _play_brush, beat, (1, 3), 0.07)
    _add_rhythm(mix, _play_shaker, beat, (0.5, 1.5, 2.5, 3.5), 0.025, 0.35)
    _save_music("calm", mix, -27)


def _record_tense() -> None:
    """Record the music of the meetings and the votes."""
    beat = 60 / 132
    mix = _Mix(_BARS * _BEATS_PER_BAR * beat, is_loop=True)
    chords = ["a3 c4 e4", "f3 a3 c4", "d4 f4 a4", "e4 g4 b4"] * 2
    notes = [chord.split() for chord in chords]
    line = " ".join(f"{x}:.5 {y}:.5 {z}:.5 {y}:.5 " * 2 for x, y, z in notes)
    _add_line(mix, _play_console, beat, line, 0.06, side=-0.25, echo=0.2)
    line = " ".join(f"{root}:.5 " * 8 for root in ["a2", "f2", "d2", "e2"] * 2)
    _add_line(mix, _play_bass, beat, line, 0.2, echo=0.05)
    line = (
        "a4:1 c5:1 e5:1.5 d5:.5 c5:2 r:2 f5:1 e5:1 d5:1.5 c5:.5 b4:2 r:2 "
        "a4:1 c5:1 e5:1.5 g5:.5 a5:2 r:2 f5:1 a5:1 f5:1.5 d5:.5 e5:2 r:2"
    )
    _add_line(mix, _play_marimba, beat, line, 0.17, side=0.2)
    _add_rhythm(mix, _play_drum, beat, (0, 1, 2, 3), 0.24)
    _add_rhythm(mix, _play_brush, beat, (1, 3), 0.08)
    _save_music("tense", mix, -26.5)


# Write each short sound: its volume, and what each instrument plays, as its
# notes with their second, and its part in the mix.
_CUES: dict[str, tuple[float, list[tuple[_Instrument, str, float]]]] = {
    "tap": (0.21, [(_play_bubble, "e5@0", 1)]),
    "refuse": (0.25, [(_play_console, "d4@0 d4@.12", 1)]),
    "whisper": (0.22, [(_play_bubble, "g4@0 d5@.09", 1)]),
    "step": (0.12, [(_play_marimba, "c4@0", 1)]),
    "arrive": (0.34, [(_play_console, "g4@0 c5@.09 e5@.18", 1)]),
    "depart": (0.3, [(_play_console, "d5@0 a4@.11", 1)]),
    "ready": (0.34, [(_play_marimba, "e5@0 b5@.12", 1)]),
    "round": (
        0.6,
        [
            (_play_marimba, "g4@0 a4@.15 d5@.3 e5@.45 g5@.7", 0.4),
            (_play_bass, "c3@0 g2@.3 c3@.7", 0.45),
            (_play_brush, "c4@.7", 0.15),
        ],
    ),
    "meeting": (
        0.6,
        [
            (_play_console, "c5@0 g4@.13 c5@.26 e5@.39", 0.35),
            (_play_marimba, "c5@0 g4@.13 c5@.26 e5@.39", 0.35),
            (_play_bass, "c3@0 g2@.26", 0.45),
        ],
    ),
    "vote": (
        0.45,
        [(_play_marimba, "e5@0", 0.5), (_play_drum, "c4@0", 0.5)],
    ),
    "message": (0.34, [(_play_bubble, "c5@0 g5@.09", 1)]),
    "repair": (0.6, [(_play_console, "c5@0 e5@.07 g5@.14 c6@.21", 1)]),
    "sabotage": (
        0.6,
        [
            (_play_console, "a4@0 f4@.14 d4@.28", 0.4),
            (_play_drum, "c4@0 c4@.28", 0.6),
        ],
    ),
    "right": (
        0.6,
        [
            (_play_marimba, "c5@0 g5@.1 d6@.2 e6@.3", 0.45),
            (_play_console, "c5@0 g5@.1 d6@.2 e6@.3", 0.18),
        ],
    ),
    "wrong": (0.38, [(_play_console, "e4@0 c4@.14", 1)]),
    "nobody": (0.45, [(_play_marimba, "d5@0 d5@.2 c5@.4", 1)]),
    "victory": (
        0.6,
        [
            (_play_console, "c5@0 e5@.13 g5@.26 a5@.39 g5@.52 c6@.72", 0.28),
            (_play_marimba, "c5@0 e5@.13 g5@.26 a5@.39 g5@.52 c6@.72", 0.34),
            (_play_bass, "c3@0 f2@.39 c3@.72", 0.45),
        ],
    ),
    "defeat": (
        0.6,
        [
            (_play_marimba, "g5@0 e5@.2 d5@.4 c5@.6 a4@.9", 0.4),
            (_play_bass, "c3@0 g2@.4 a2@.9", 0.45),
        ],
    ),
    "tick": (0.22, [(_play_marimba, "g4@0", 1)]),
    "tock": (0.3, [(_play_marimba, "d5@0", 1)]),
    "answers": (
        0.5,
        [
            (_play_marimba, "a4@0 c5@.12 d5@.24 g5@.42", 0.4),
            (_play_bubble, "g5@.42", 0.25),
        ],
    ),
}


def _record_cues() -> None:
    """Record every short sound, without the silence after it."""
    for name, (volume, parts) in _CUES.items():
        mix = _Mix(3, is_loop=False)
        for instrument, notes, gain in parts:
            for word in notes.split():
                note, at = word.split("@")
                mix.add(instrument(_compute_hertz(note), 0.28), float(at), gain)
        sound = mix.render()
        sound *= volume / np.abs(sound).max()
        heard = np.flatnonzero(np.abs(sound).max(axis=1) > _SILENCE)
        sound = sound[: heard[-1] + 1]
        fade = min(len(sound), _RATE // 20)
        sound[-fade:] *= np.linspace(1, 0, fade)[:, np.newaxis]
        _save(name, sound, "-ac", "1", "-b:a", "64k")


def main() -> None:
    """Record everything again."""
    _OUTPUT.mkdir(parents=True, exist_ok=True)
    for old in _OUTPUT.glob("*.mp3"):
        old.unlink()
    _record_calm()
    _record_tense()
    _record_cues()


if __name__ == "__main__":
    main()
