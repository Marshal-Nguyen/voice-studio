# Voice model benchmark

How clearly do the six voice-cloning models speak the app's 70 languages? Every model read the same sentences in the
voices of native speakers, a speech recogniser wrote down what it heard, and that was compared with the text. Run on
14 December 2026 on an NVIDIA RTX 4070 (12 GB); Qwen3-TTS was added on 20 December.

## Status

| Status | Wrong letters | Meaning kept |
| --- | --- | --- |
| **Good** | up to 5 % | at least 90 % |
| **Fair** | up to 10 % | at least 80 % |
| **Weak** | anything worse | |
| **Not measured** | - | - |

A language needs both scores for a status. The limits are our own choice, not a standard. The scores, the status and
the speed of every model are in
[`voice_quality.json`](../engine/src/mimvox_engine/backends/voice_quality.json).

Languages with each status:

| Model | Good | Fair | Weak | Not measured |
| --- | ---: | ---: | ---: | ---: |
| OmniVoice | 64 | 4 | 2 | - |
| dots.tts | 47 | 13 | 10 | - |
| ZONOS3-Mini | 32 | 8 | 3 | 27 |
| VoxCPM2 | 25 | 5 | 0 | 40 |
| Chatterbox | 19 | 3 | 1 | 47 |
| Qwen3-TTS | 10 | 0 | 0 | 60 |
| Best without OmniVoice | 56 | 10 | 4 | - |

Without OmniVoice, 66 of the 70 languages are Good or Fair. The four Weak ones are Bashkir, Welsh, Mongolian and
Basque.

## Speed

Seconds of speech made in one second of work, over all sentences, with the model already loaded. Higher is faster.
A language changes it much less than the model does.

| Model | Speed |
| --- | ---: |
| ZONOS3-Mini | 13.7 |
| OmniVoice | 7.8 |
| dots.tts | 5.0 |
| Chatterbox | 2.8 |
| Qwen3-TTS | 2.6 |
| VoxCPM2 | 1.1 |

Qwen3-TTS made 3.5 seconds of speech per second on 20 December. The other models also ran about 1.35 times faster that
day than on 14 December, so its number here is divided by that.

## What was tested

| Model | Languages tested |
| --- | --- |
| OmniVoice | 70 |
| dots.tts | 70, to see where it can replace OmniVoice |
| ZONOS3-Mini | 43 |
| VoxCPM2 | 30 |
| Chatterbox | 23 |
| Qwen3-TTS | 10 |

A dash in the results means not measured: the model does not speak the language.

- **Sentences:** 24 per language from FLORES-200, a set of sentences translated by people. Each is the same sentence in
  all languages, 45-95 letters long in English. None has digits, because a number can be read in several ways.
- **Voices:** two native speakers per language, 12 sentences each, from recordings of 5-12 s. They are a woman and a man,
  except in Tagalog and Lao (two men) and Burmese (two women). The recordings come from FLEURS and FLEURS-R, Common
  Voice (Bashkir and Basque) and Higgs-Multilingual-Eval (Galician, Khmer, Burmese and Tagalog).
- **Takes:** one per sentence, 5,664 recordings, through the app's own model code.
- **Qwen3-TTS** read the same sentences six days later, 240 more recordings, in other voices: the recordings of 14 December
  were no longer there. A man and a woman from FLEURS speak in each of its ten languages. ZONOS3-Mini read them again as a
  check and came within 1.3 points of its earlier number in every language but Japanese, where the woman's voice made it
  go silent for part of three sentences (11.3 % instead of 0.7 %).
- **Repeats:** the five languages that came out Weak without OmniVoice, or near the limit, were tested five more times
  with OmniVoice and dots.tts, each time with 24 other sentences: 1,200 more recordings. Their results below are for all
  144 sentences.

dots.tts over the six runs:

| Language | Wrong letters, % | Meaning kept, % | Status |
| --- | --- | --- | --- |
| Bashkir | 10.2-11.3, all together 10.9 | 81-92, all together 85 | Weak |
| Welsh | 9.2-11.9, all together 10.1 | 68-82, all together 75 | Weak |
| Mongolian | 10.2-14.7, all together 11.9 | 71-85, all together 76 | Weak |
| Basque | 7.8-9.9, all together 8.6 | 70-77, all together 73 | Weak |
| Cantonese | 6.2-11.8, all together 9.4 | 84-94, all together 89 | Fair |

## How it was measured

| Model | Used for |
| --- | --- |
| MMS-1b-all | Listening in 65 languages. It writes down sounds and does not guess words, so it does not hide mistakes. |
| Whisper large-v3-turbo | Listening in Chinese, Cantonese, Japanese, Korean and Vietnamese, where MMS mixes up words that sound alike. |
| Hy-MT3 7B | Translating what was heard into English, for the meaning. |

**Wrong letters, %** (lower is better): the letters that were changed, missing or added, divided by the letters in the
text. Case, spaces and punctuation do not count. Chinese and Cantonese are counted in syllables and Japanese in kana, by
how they sound, so characters that sound the same are not errors. Serbian is compared in Latin letters.

**Meaning kept, %** (higher is better): what was heard is translated into English and compared with the original English
sentence (chrF). The result is divided by the score of the correct text translated the same way, so 100 means that
nothing was lost on the way through speech.

Each recording was also checked for missing beginnings and ends, long gaps and extra words. That found faults in
our own code, and the affected recordings were made again with them fixed:

- dots.tts took the silence added after some voice samples for the end of the speech and said nothing, in 398 of 1,656
  recordings. It now tries again without that silence.
- ZONOS3-Mini stopped at the first comma in languages written without spaces, and Chatterbox had too little time for
  Chinese, Japanese and Korean.

Words that a model skipped or invented by itself were left in and count as errors. Two recordings stayed almost silent:
one of ZONOS3-Mini in Arabic and one of dots.tts in Tagalog.

## What the numbers do not say

- **The listener makes mistakes too.** On recordings of real native speakers it got about 22 % of the letters wrong in
  Lao, 11-14 % in Assamese, Burmese, Welsh and Urdu, and 7-10 % in Gujarati, Mongolian, Marathi, Khmer, Icelandic and
  Odia. In the other languages it was at most 6 %, except Chinese (15 %, mostly foreign names). English, Japanese,
  Korean, Serbian and Telugu had no suitable recording to check. Where the share is high, a model may be better
  than its number.
- **24 sentences is a small sample.** A value can move by a point or two, and by more where it is high. Assamese and
  Hebrew are right at the limit between Fair and Weak, and so is Welsh by its wrong letters.
- **The models got the right words of the voice sample.** OmniVoice, dots.tts, VoxCPM2 and Qwen3-TTS need to know what is said in
  it, and the app asks Whisper, which writes nonsense for some languages. When the voice itself speaks such a language, the app
  does much worse than these tables. With Whisper's words OmniVoice got 75 % of the letters wrong in Burmese, 47 % in
  Khmer, 45 % in Mongolian, 37 % in Georgian, and 20-25 % in Telugu, Marathi and Odia. ZONOS3-Mini and Chatterbox do not
  need the words.
- **The voice matters.** The same model can be clear in one voice and worse in another: ZONOS3-Mini in Georgian got 23 %
  wrong in one and 7 % in the other.
- **No native speaker listened.** Accent, stress, naturalness and closeness to the voice were not measured.
- **The sentences are public,** so a model may have seen the texts in training.

## Wrong letters, %

| Language | OmniVoice | dots.tts | ZONOS3-Mini | VoxCPM2 | Chatterbox | Qwen3-TTS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Arabic | 3.5 | 20.8 | 6.6 | 4.8 | 6.3 | - |
| Assamese | 4.3 | 10.0 | - | - | - | - |
| Bashkir | 0.9 | 10.9 | - | - | - | - |
| Basque | 2.7 | 8.6 | - | - | - | - |
| Belarusian | 0.8 | 2.4 | - | - | - | - |
| Bengali | 3.8 | 6.8 | 6.5 | - | - | - |
| Bosnian | 2.3 | 0.9 | - | - | - | - |
| Bulgarian | 0.7 | 1.3 | 1.3 | - | - | - |
| Burmese | 7.0 | 12.2 | - | 3.9 | - | - |
| Cantonese | 6.2 | 9.4 | - | - | - | - |
| Catalan | 0.8 | 3.5 | - | - | - | - |
| Chinese | 0.2 | 0.6 | 0.4 | 1.2 | 1.2 | 0.8 |
| Croatian | 1.5 | 2.2 | - | - | - | - |
| Czech | 1.6 | 3.9 | 1.6 | - | - | - |
| Danish | 3.0 | 4.2 | 4.0 | 5.3 | 3.5 | - |
| Dutch | 1.1 | 3.4 | 1.0 | 5.6 | 1.3 | - |
| English | 0.5 | 0.6 | 0.6 | 0.7 | 0.4 | 1.4 |
| Estonian | 0.8 | 1.1 | - | - | - | - |
| Finnish | 1.0 | 1.7 | 0.8 | 0.8 | 1.5 | - |
| French | 0.9 | 3.6 | 1.1 | 3.5 | 1.4 | 1.0 |
| Galician | 0.8 | 1.3 | - | - | - | - |
| Georgian | 0.9 | 3.6 | 14.8 | - | - | - |
| German | 0.7 | 1.0 | 0.7 | 0.5 | 1.4 | 0.4 |
| Greek | 2.6 | 4.5 | 2.8 | 3.9 | 3.8 | - |
| Gujarati | 2.9 | 5.3 | 6.8 | - | - | - |
| Hebrew | 14.6 | 29.6 | 10.6 | 9.9 | 34.5 | - |
| Hindi | 2.8 | 3.1 | 4.1 | 2.7 | 5.1 | - |
| Hungarian | 1.3 | 3.1 | 1.0 | - | - | - |
| Icelandic | 3.6 | 5.4 | - | - | - | - |
| Indonesian | 0.8 | 1.3 | 0.8 | 1.1 | - | - |
| Italian | 0.3 | 0.5 | 0.4 | 1.6 | 1.1 | 0.3 |
| Japanese | 1.1 | 5.4 | 0.7 | 1.9 | 1.4 | 2.1 |
| Kannada | 1.2 | 1.5 | 3.9 | - | - | - |
| Kazakh | 0.5 | 1.5 | - | - | - | - |
| Khmer | 11.4 | 24.9 | - | 7.0 | - | - |
| Korean | 0.3 | 4.9 | 0.9 | 0.0 | 2.2 | 0.1 |
| Lao | 5.8 | 13.5 | - | 4.9 | - | - |
| Latvian | 0.9 | 1.3 | - | - | - | - |
| Lithuanian | 1.6 | 2.7 | - | - | - | - |
| Macedonian | 0.4 | 0.8 | - | - | - | - |
| Malay | 0.8 | 1.1 | 1.3 | 0.8 | 1.1 | - |
| Malayalam | 2.0 | 3.1 | 5.1 | - | - | - |
| Maltese | 1.4 | 1.5 | - | - | - | - |
| Marathi | 2.1 | 3.4 | 6.3 | - | - | - |
| Mongolian | 6.7 | 11.9 | - | - | - | - |
| Nepali | 2.0 | 3.1 | - | - | - | - |
| Norwegian | 1.6 | 3.7 | 3.5 | 1.9 | 5.7 | - |
| Odia | 3.0 | 6.1 | 21.6 | - | - | - |
| Persian | 2.9 | 8.4 | - | - | - | - |
| Polish | 0.8 | 2.2 | 1.1 | 3.0 | 1.2 | - |
| Portuguese | 0.3 | 2.6 | 0.2 | 0.7 | 0.9 | 1.4 |
| Punjabi | 2.0 | 2.3 | 9.0 | - | - | - |
| Romanian | 0.5 | 1.6 | 1.2 | - | - | - |
| Russian | 0.8 | 3.6 | 1.4 | 1.5 | 3.0 | 1.7 |
| Serbian | 0.8 | 2.0 | - | - | - | - |
| Slovak | 0.7 | 1.2 | 2.5 | - | - | - |
| Slovenian | 1.1 | 2.0 | - | - | - | - |
| Spanish | 0.3 | 0.6 | 0.4 | 0.3 | 0.6 | 0.5 |
| Swahili | 0.8 | 1.5 | - | 9.2 | 1.0 | - |
| Swedish | 1.9 | 2.9 | 2.9 | 2.6 | 3.2 | - |
| Tagalog | 1.0 | 4.9 | 1.5 | 0.7 | - | - |
| Tamil | 3.1 | 4.5 | 3.9 | - | - | - |
| Telugu | 3.2 | 5.8 | 4.2 | - | - | - |
| Thai | 3.9 | 10.2 | 7.4 | 4.5 | - | - |
| Turkish | 1.5 | 5.8 | 1.3 | 3.0 | 2.3 | - |
| Ukrainian | 0.5 | 2.0 | 1.7 | - | - | - |
| Urdu | 3.5 | 6.7 | 8.0 | - | - | - |
| Uzbek | 3.6 | 3.4 | - | - | - | - |
| Vietnamese | 0.4 | 3.7 | 1.2 | 0.2 | - | - |
| Welsh | 2.8 | 10.1 | - | - | - | - |

## Meaning kept, %

| Language | OmniVoice | dots.tts | ZONOS3-Mini | VoxCPM2 | Chatterbox | Qwen3-TTS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Arabic | 95 | 61 | 91 | 96 | 91 | - |
| Assamese | 99 | 89 | - | - | - | - |
| Bashkir | 99 | 85 | - | - | - | - |
| Basque | 93 | 73 | - | - | - | - |
| Belarusian | 97 | 95 | - | - | - | - |
| Bengali | 100 | 96 | 96 | - | - | - |
| Bosnian | 97 | 99 | - | - | - | - |
| Bulgarian | 99 | 97 | 95 | - | - | - |
| Burmese | 88 | 74 | - | 93 | - | - |
| Cantonese | 93 | 89 | - | - | - | - |
| Catalan | 97 | 95 | - | - | - | - |
| Chinese | 100 | 99 | 98 | 99 | 99 | 98 |
| Croatian | 98 | 98 | - | - | - | - |
| Czech | 95 | 95 | 97 | - | - | - |
| Danish | 95 | 92 | 94 | 91 | 94 | - |
| Dutch | 100 | 99 | 100 | 95 | 99 | - |
| English | 98 | 98 | 98 | 97 | 98 | 96 |
| Estonian | 94 | 97 | - | - | - | - |
| Finnish | 94 | 99 | 98 | 97 | 98 | - |
| French | 100 | 97 | 98 | 97 | 99 | 99 |
| Galician | 98 | 97 | - | - | - | - |
| Georgian | 98 | 91 | 89 | - | - | - |
| German | 99 | 99 | 99 | 100 | 98 | 99 |
| Greek | 94 | 93 | 98 | 96 | 95 | - |
| Gujarati | 94 | 89 | 90 | - | - | - |
| Hebrew | 72 | 52 | 80 | 83 | 46 | - |
| Hindi | 99 | 99 | 98 | 100 | 99 | - |
| Hungarian | 95 | 87 | 93 | - | - | - |
| Icelandic | 95 | 93 | - | - | - | - |
| Indonesian | 100 | 100 | 99 | 99 | - | - |
| Italian | 99 | 99 | 100 | 99 | 98 | 100 |
| Japanese | 99 | 89 | 99 | 95 | 91 | 93 |
| Kannada | 99 | 96 | 93 | - | - | - |
| Kazakh | 95 | 94 | - | - | - | - |
| Khmer | 85 | 64 | - | 94 | - | - |
| Korean | 100 | 85 | 99 | 100 | 99 | 100 |
| Lao | 93 | 88 | - | 97 | - | - |
| Latvian | 98 | 96 | - | - | - | - |
| Lithuanian | 99 | 98 | - | - | - | - |
| Macedonian | 98 | 100 | - | - | - | - |
| Malay | 98 | 97 | 96 | 98 | 96 | - |
| Malayalam | 99 | 94 | 93 | - | - | - |
| Maltese | 98 | 97 | - | - | - | - |
| Marathi | 91 | 95 | 85 | - | - | - |
| Mongolian | 88 | 76 | - | - | - | - |
| Nepali | 94 | 92 | - | - | - | - |
| Norwegian | 97 | 96 | 94 | 96 | 86 | - |
| Odia | 92 | 90 | 80 | - | - | - |
| Persian | 98 | 88 | - | - | - | - |
| Polish | 100 | 99 | 100 | 98 | 100 | - |
| Portuguese | 99 | 95 | 99 | 98 | 98 | 99 |
| Punjabi | 100 | 99 | 93 | - | - | - |
| Romanian | 100 | 96 | 98 | - | - | - |
| Russian | 99 | 98 | 95 | 99 | 95 | 98 |
| Serbian | 98 | 95 | - | - | - | - |
| Slovak | 99 | 96 | 93 | - | - | - |
| Slovenian | 96 | 97 | - | - | - | - |
| Spanish | 99 | 98 | 99 | 99 | 99 | 99 |
| Swahili | 97 | 92 | - | 83 | 94 | - |
| Swedish | 97 | 94 | 95 | 94 | 95 | - |
| Tagalog | 97 | 90 | 93 | 100 | - | - |
| Tamil | 96 | 92 | 92 | - | - | - |
| Telugu | 93 | 91 | 92 | - | - | - |
| Thai | 92 | 80 | 89 | 96 | - | - |
| Turkish | 99 | 88 | 98 | 95 | 96 | - |
| Ukrainian | 100 | 96 | 95 | - | - | - |
| Urdu | 92 | 86 | 85 | - | - | - |
| Uzbek | 93 | 93 | - | - | - | - |
| Vietnamese | 98 | 92 | 98 | 100 | - | - |
| Welsh | 93 | 75 | - | - | - | - |
