# Sounds of the game

`scripts/record_sounds.py` has the notes and computes every sound and both
pieces of music. The page only has the audio files, in `frontend/public/sound`.

## Origin

- **Notes.** Written for this game. They do not come from a song, another game
  or a library.
- **Instruments.** Each one is a formula in the script. There are no samples or
  recordings of anybody, so there is no license to follow nor author to credit.
- **Chords.** The music uses common sequences of four chords, which thousands of
  songs share and [nobody owns](https://law.justia.com/cases/federal/appellate-courts/ca2/23-905/23-905-2024-11-01.html).
- **Programs.** NumPy and FFmpeg make the files. We do not distribute them.

On 2027-01-02 we searched the web for the first notes of the calm melody and
found no song with them. No search covers every song that exists.

The first sound of a right vote went up from G to C. It was changed because the
coin of Super Mario, from [B to E](https://www.mariowiki.com/Coin_(sound_effect)),
makes the same jump. Avoid sounds that remind of a known game.

## Record again

Do it after changing a note:

```sh
docker compose run --rm --build sounds
```

A test of the page fails if a sound has no file.
