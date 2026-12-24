# Test of the licence mark

Can the licence number still be read from the sound after somebody copies, converts or uploads it? Tested on
16 December 2026 with recordings of 40 readers.

In short:

- From one minute of speech the number was read in all 40 clips from YouTube, in 39 or 40 of 40 after MP3, AAC, Opus at
  64 kbit/s and quiet music, and in 36 of 40 after Opus at 48 kbit/s. With 20 seconds from YouTube it was read in 26 of
  40, and with 10 seconds in 11.
- In speech that Mimvox made under a licence number, the number was named for all 15 voices after MP3, AAC and Opus, and
  for 10 of 15 when cut to 10 seconds. That is a small sample with one voice model.
- Speech without a mark gave no number. No wrong number came from ordinary copies and cuts. Wrong numbers did come from
  files made on purpose: three or more marks laid over each other, or licences cut together exactly in step with the
  mark.
- The mark is evidence. It is not a lock and not proof of copyright, and somebody with the skill can remove it.

## What the mark is

Speech made with Mimvox carries a number twice: in the file's tag and in the sound. Under a commercial licence it is
the licence number, otherwise 0, "Mimvox, no licence". Anybody can read, change or remove a tag. The mark in the
sound is harder to lose by accident, and this page is about that one.

The mark makes 70 narrow bands of the sound (300 Hz to about 7 kHz) up to 0.5 dB louder or quieter, in a pattern that
repeats every 1.92 seconds. It only scales what is there, so pauses stay silent. The change is on average 28 dB below
the speech (26.6 to 31.2 dB over the 40 readers).

It is for one case: somebody uses your recording as theirs, and you want to show that it was made under your licence.
It does not stop the copying, and it does not find copies for you. You need a copy of the sound to check.

## When a number counts as read

The reader always has a likeliest number, also for sound without a mark. The app names it only when it is over three
limits:

| Limit | What it asks | At least | Highest without a mark | Highest of a wrong number |
| --- | --- | ---: | ---: | --- |
| Height | Is there a mark? How far the number is above the average number | 6.0 | 4.88 | Over the limit |
| Lead | Is it this number? How far it is above the next number | 1.8 | 1.13 | 1.22 with one licence in the sound, 10.97 with several |
| Unity | Do all parts of the sound say the same number? | 3.0 | - | 1.92 with ordinary cuts, 4.09 in files made to deceive it |

All three are in standard deviations of chance. Height and lead keep out sound without a mark. Unity is for sound with
several licences: a number that is near all of them can win there, although nobody used it.

**Named** in the tables means the right number, over all three limits. **Likeliest** means that the right number came
first, whether or not it was over the limits. The app does not show a number that is only the likeliest, so **Named** is
the result.

The limits are used in two ways, and the tables say which:

- **One window:** the whole clip is judged once. This is what `bench.py run` and `bench.py youtube-read` do.
- **Whole reader:** as in the app, which judges windows of 17, 29 and 58 seconds and names every number that is over the
  limits in one of them. It can name more clips, because a part of a clip can be clearer than all of it. When it finds
  nothing, it searches other speeds, where the lead must be 2.0. Only the rows with a change of speed and the speech
  made by Mimvox include that search.

## What was tested

- **Speech:** the 40 readers of LibriSpeech's `dev-clean` set, English audiobook recordings at 16 kHz. They are people,
  not voices made by Mimvox, which have [a small test of their own](#speech-made-by-mimvox).
- **Clips:** the first 60 seconds of every reader, each with another random number, marked sentence by sentence as the
  app does it, at 44.1 kHz and at the strength that the app uses.
- **Programs:** ffmpeg 7.1.1 with its own AAC encoder, LAME 3.100 for MP3 and libopus 1.5.2, on a Mac with Apple
  silicon.

## Copies and conversions

40 clips of 60 seconds for each row. The last two columns are the lowest values of a right number in one window, named
or not; under 1.8 for the lead or 3.0 for the unity it is not named.

| Change | Named, one window | Named, whole reader | Likeliest | Lowest lead | Lowest unity |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | 40 | 40 | 40 | 3.16 | 3.15 |
| MP3, 128 kbit/s | 40 | 40 | 40 | 3.57 | 3.01 |
| MP3, 64 kbit/s | 39 | 40 | 40 | 2.37 | 2.74 |
| AAC, 128 kbit/s | 39 | 40 | 40 | 3.28 | 2.76 |
| AAC, 96 kbit/s | 40 | 40 | 40 | 2.82 | 3.43 |
| Opus, 64 kbit/s | 40 | 40 | 40 | 3.30 | 3.12 |
| Opus, 48 kbit/s | 36 | 39 | 40 | 0.97 | 1.90 |
| AAC 128, then Opus 64 | 39 | 40 | 40 | 2.83 | 2.76 |
| Music 15 dB below the voice, then AAC 128 | 39 | 40 | 40 | 2.20 | 2.85 |
| Slower, 0.95 times, same pitch | 38 | 38 | 40 | 2.99 | 2.57 |
| Faster, 1.053 times, same pitch | 36 | 37 | 39 | 3.16 | 2.41 |
| Faster, 1.04 times, higher pitch | 40 | 40 | 40 | 3.27 | 3.46 |
| Cut to 10 seconds | 11 | 11 | 35 | 0.22 | -0.10 |

No wrong number was named. The music is made by the test itself: chords with a beat.

## How much speech it needs

The first seconds of each of the 40 readers. Each cell: named of 40 by one window / by the whole reader.

| Seconds | No change | AAC, 128 kbit/s | MP3, 64 kbit/s | Opus, 48 kbit/s |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 37 / 37 | 36 / 36 | 36 / 36 | 29 / 29 |
| 30 | 39 / 40 | 39 / 40 | 38 / 40 | 34 / 38 |
| 45 | 40 / 40 | 38 / 40 | 38 / 40 | 35 / 38 |
| 60 | 40 / 40 | 39 / 40 | 39 / 40 | 36 / 39 |
| 90 | 40 / 40 | 40 / 40 | 40 / 40 | 38 / 39 |
| 120 | 40 / 40 | 40 / 40 | 40 / 40 | 39 / 40 |
| 180 | 40 / 40 | 40 / 40 | 40 / 40 | 40 / 40 |

No wrong number was named.

**Use at least 90 seconds of speech, and 180 seconds when the copy is strongly compressed.** These are the shortest
lengths in the table at which both rules named all 40. Pauses do not count as speech. 40 of 40 is not a promise: with 40
clips, a miss in up to about 7 of 100 cases could stay unseen.

## YouTube

The 40 clips were uploaded as one private video of 41 minutes, with the sound as AAC at 256 kbit/s. The owner then
downloaded it from YouTube Studio. That copy was encoded by YouTube: AAC-LC, 128 kbit/s, 44.1 kHz, stereo.

| Part of every clip | Clips | Likeliest | Named, one window | Named, whole reader |
| --- | ---: | ---: | ---: | ---: |
| All 60 seconds | 40 | 40 | 40 | 40 |
| First 45 seconds | 40 | 40 | 39 | 39 |
| First 30 seconds | 40 | 40 | 33 | 34 |
| First 20 seconds | 40 | 39 | 26 | 26 |
| Every 20 seconds (three parts of each clip) | 120 | 119 | 80 | 80 |
| The same 120 parts before the upload | 120 | 118 | 83 | 83 |

Read as one file of 41 minutes, the app's reader found all 40 marks and no other number, with each start and end right
to 12 seconds. The last two rows are close, so most of the misses with 20 seconds come from the short piece and not from
YouTube.

This is one upload and one of YouTube's copies, the one that the owner gets. Not tested: a copy that a stranger
downloads, YouTube's Opus sound, and a video that was downloaded and uploaded again.

## Short pieces in a long file

One marked part inside 10 minutes of other speech, 60 files for each cell, without a conversion. Rule: whole reader.

| Length of the marked part | Named, the rest has no mark | Named, the rest has another licence |
| ---: | ---: | ---: |
| 15 s | 36 of 60 | 37 of 60 |
| 20 s | 42 of 60 | 43 of 60 |
| 25 s | 46 of 60 | 47 of 60 |
| 30 s | 53 of 60 | 53 of 60 |
| 40 s | 56 of 60 | 56 of 60 |

No wrong number was named in these 600 files.

## Several licences in one file

Files of two minutes in which the licence changes after every 1 to 3 sentences, and files with one mark that is weaker
than the app makes it. Rule: whole reader.

| File | Files | Files with at least one right number | Licences found | Wrong numbers |
| --- | ---: | ---: | ---: | ---: |
| Two licences in turn | 400 | 385 | 654 of 800 | 0 |
| Three licences in turn | 400 | 338 | 623 of 1,200 | 0 |
| One licence at 20 to 60 % of the app's strength | 400 | 71 | 71 of 400 | 0 |

So a file can contain speech of a licence that was not heard. In 116 of the 400 files with two licences only one of them
was named.

### Files made to give a wrong number

A wrong number is worse than a missed one, so this was tested apart. A **bad set** is a set of licences whose numbers
all lie close to one other number that nobody used. Licence numbers are given out at random, and by our count only
about 3 or 4 of a million sets of three are that bad. Rule: whole reader.

| File | Files | Files with a wrong number |
| --- | ---: | ---: |
| 2 to 6 licences, 10 and 20 minutes, most of them bad sets, plain or after AAC or Opus | 720 | 0 |
| Other bad sets of 3 to 6 licences, 10 minutes, changing every 1 to 8 seconds, with conversions and speed changes | 336 | 0 |
| The same, but every cut lies exactly on a multiple of the mark's 1.92 seconds | 112 | 8 |
| Random licences, every cut on a multiple of 1.92 seconds, 2 minutes | 240 | 0 |
| 2 random licences laid over the same 60 seconds | 50 | 0 |
| 3 to 5 random licences laid over the same 60 seconds | 150 | 14 |
| A bad set of 3 licences laid over the same 60 seconds | 10 | 10 |

Ordinary cutting did not give a wrong number. Somebody who marks the same sound several times can get one, and the app
then names a licence that has nothing to do with the file. Mimvox itself marks every piece of speech once. With a second
mark laid over the first, 47 of 50 files gave no number at all.

These files use the speech of the same 40 readers again and again, so they are not that many independent cases.

## Speech made by Mimvox

Mimvox's engine made this speech and put the mark in itself, as in normal use. The voices were cloned from readers of
LibriSpeech and read texts from public domain books. Rule: whole reader, through the app's own file check.

### Under a licence

The engine ran in Commercial mode with a test number. ZONOS3-Mini spoke with 15 voices, 8 women and 7 men: 12 in
English and 3 in Ukrainian, 93 to 162 seconds each. Voices, texts and changes were fixed before the test, and all 15
voices are counted.

| File | The right number named | Nothing named | Another number named |
| --- | ---: | ---: | ---: |
| WAV as the app saved it | 15 | 0 | 0 |
| The same without its tag | 15 | 0 | 0 |
| AAC, 128 kbit/s | 15 | 0 | 0 |
| MP3, 64 kbit/s | 15 | 0 | 0 |
| Opus, 48 kbit/s | 15 | 0 | 0 |
| Music 15 dB below the voice, then AAC 128 | 15 | 0 | 0 |
| First 60 seconds | 15 | 0 | 0 |
| First 60 seconds, Opus 48 kbit/s | 15 | 0 | 0 |
| First 20 seconds | 15 | 0 | 0 |
| Cut to 10 seconds | 10 | 5 | 0 |

The tag of all 15 saved files named the licence too.

- **15 voices are a small sample.** With 15 of 15, a miss in up to about 18 of 100 cases could stay unseen. The table
  does not show that generated speech is easier to read than the recordings above.
- **Not all of the speech was good.** A speech recogniser found stretches of invented words in 6 of the 15 files: 4 of
  the 12 in English and 2 of the 3 in Ukrainian. The mark was read in these files too.
- **It was made on the processor.** A first run on the graphics chip of the same Mac gave mostly nonsense, from a
  fault that has been fixed since, and was stopped at the second voice. It is not counted.
- **The other voice models were not tested** under a licence: dots.tts, VoxCPM2 and Chatterbox.

### Without a licence

OmniVoice spoke with four voices in Personal mode, three in English and one in Ukrainian, 62 to 87 seconds each. There
the mark says "Mimvox, no licence" instead of a number.

| File | Mark read | A licence number named |
| --- | ---: | ---: |
| WAV as the app saved it | 4 of 4 | 0 |
| AAC, 128 kbit/s | 4 of 4 | 0 |
| MP3, 64 kbit/s | 4 of 4 | 0 |
| Opus, 48 kbit/s | 4 of 4 | 0 |
| Music 15 dB below the voice, then AAC 128 | 4 of 4 | 0 |
| First 20 seconds | 4 of 4 | 0 |
| Cut to 10 seconds | 2 of 4 | 0 |

## Speech and music without a mark

| Sound | Different minutes of sound | Highest height | Highest lead | Numbers named |
| --- | ---: | ---: | ---: | ---: |
| Speech | 300 | 4.75 | 1.07 | 0 |
| The same speech after AAC 128 | the same 300 | 4.81 | 1.00 | 0 |
| A part of it, searched at 80 other speeds | 60 | 4.41 | 1.12 | 0 |
| The same speech and 23 minutes more, read at 10 other speeds | 323 | 4.88 | 1.13 | 0 |
| 500 music loops, each repeated for 5 minutes, as they are and with the beat fitted to the mark | 500 loops | 4.60 | 0.83 | 0 |
| 150 such loops, 60 seconds each, at 80 other speeds | 150 loops | 4.66 | 1.04 | 0 |

The reader judges many windows that overlap: 9,210 in each of the first two rows. Without overlap there are 1,042 of 17
seconds, 625 of 29 seconds and 312 of 58 seconds, so the minutes are the fair measure. The last three rows were
measured before the limit for unity was added. That limit can only take numbers away.

Music needs its own test because a beat of 125 a minute repeats together with the mark. The reader allows for that.

## Can you hear it?

One listener with headphones heard 20 pairs of 8 seconds, one recording of each pair marked, and had to say which. The
answer was right in 12 of 20. Guessing gives about 10, and 15 or more was set as the limit for "can be heard".

So this listener could not tell them apart reliably. That does not show that nobody can: it was one person, one pair
of headphones and English speech.

## What removes or breaks the mark

- **Somebody who wants to remove it.** The pattern is in the public source code. A person with the skill can remove the
  mark, or add another number, also to sound that Mimvox did not make. Apart from the files made to give a wrong number,
  the test covers ordinary copying and not attacks.
- **A second mark.** Laid over the first one, it hides both in most cases. See "Files made to give a wrong number".
- **Little speech.** See the tables above. The shortest window in the app is 17 seconds; a shorter file is judged whole.
- **Speed changes.** The app tries 0.9 to 1.1 times the speed, and only when it found nothing at the normal speed, on
  one minute at the start, the middle and the end. It misses larger changes, a speed that keeps changing, and a
  changed part elsewhere in a long file.
- **Not tested:** recording the sound again with a microphone, louder music or noise over the voice, noise removal,
  voice changers, separating the voice from music, bit rates lower than in the table, and platforms other than YouTube.

## Other marks that were tried

Both were tried with the same speech and the same numbers, which our own code put into them and read back. Few clips
were used, because neither came near what was needed. The results say nothing about other uses of these marks.

| Mark | What happened | Clips |
| --- | --- | ---: |
| AudioSeal 0.2.1 | At full strength, 29.5 dB below the speech, a listener heard it in 18 of 20 pairs, as a hum in the pauses. The right number came first in 8 of 8 clips after AAC 96, 7 of 8 after Opus 48, 5 of 8 with music and 5 of 8 cut to 10 seconds. The wrong numbers looked as sure as right ones. Made to follow the loudness of the speech, so that it is harder to hear, it gave at most 4 of 8 | 8 |
| WavMark 0.0.3 | Adding it took 0.38 to 0.47 seconds for a second of sound; the limit was 0.1. Our reader found no right number, even in unchanged sound. We did not look for the reason, so the fault may be in how we read it | 2 |

Mimvox's own mark takes about 0.001 seconds for a second of sound and needs no model.

## Repeat the test

You need [uv](https://docs.astral.sh/uv/), ffmpeg with LAME and libopus, and LibriSpeech's `dev-clean.tar.gz` from
[openslr.org/12](https://www.openslr.org/12). Unpack it so that `WORK/speech/LibriSpeech/dev-clean` exists, where
`WORK` is any folder outside the repository. Then, in the repository:

```
uv run tools/mark/bench.py run WORK
uv run tools/mark/bench.py unmarked WORK --hours 5
uv run tools/mark/bench.py youtube WORK
uv run tools/mark/bench.py youtube-read WORK FILE
uv run tools/mark/bench.py listen WORK
```

- `run` makes the table of copies and conversions, by one window. Its `right` is **Likeliest** here. It took about an
  hour.
- `unmarked` makes the first three rows of the table without a mark. It took about 13 minutes on 15 cores.
- `youtube` writes `WORK/youtube.mp4`. Upload it, download it again, and give that file to `youtube-read`, which judges
  60 and 20 seconds of every clip.
- `listen` writes `WORK/listen/index.html`, the blind test.

The clips and numbers are the same in every run. The other results come from short scripts around the same code
([`loudmark.py`](../engine/src/mimvox_engine/loudmark.py)) that are not in the repository: everything by the whole
reader, the lengths, the other parts from YouTube, parts of a long file, several licences, weak marks, the 10 other
speeds, the music loops and the speech made by Mimvox.

## What the numbers do not say

- **"No mark found" does not mean that Mimvox was not used.** The piece can be too short, or the mark damaged or
  removed.
- **A number is evidence, not proof.** It says that the sound carries this licence number. It does not say who owns the
  rights to the text, the voice or the recording. Somebody else can have added it, and it can also come from several
  marks laid over each other. Keep your project files and the dates of your originals too.
- **One number does not cover the whole file.** Other parts can be from another licence, or not from Mimvox.
- **Mostly English, read aloud by people.** Generated speech was measured with 19 voices: 15 under a licence with one
  voice model, and 4 without. Other languages, apart from 4 of these voices in Ukrainian, lively or shouted speech and
  singing were not measured.
- **The limits were chosen with the same set of recordings** that the tables use. Other speech can behave differently.
- **40 clips are a small sample,** and the blind test had one listener.

## Data

[LibriSpeech](https://www.openslr.org/12) by Vassil Panayotov, Guoguo Chen, Daniel Povey and Sanjeev Khudanpur, from
LibriVox's public domain audiobooks, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). For the
test the recordings were cut, joined, marked and converted. None of them is in this repository.
