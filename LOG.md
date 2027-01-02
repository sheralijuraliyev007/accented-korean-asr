## 2026-12-28
- Model: Whisper medium, temperature 0
- Data: 6 gTTS sentences, white noise, clean/20/10/5/0 dB
- Result: critical errors only at 0 dB (3 of 6), CER 0.36, flip 0
- Output changed between runs. Likely cause: gTTS made new audio each time. Fixed by reusing the files.
- Noise test: engine and chainsaw (1 ESC-50 clip each), 78 results
- Critical errors: 0 of 6 for both at 0 dB, 3 of 6 for white noise
- Checked by ear: engine noise is clearly audible at 0 dB
- Limit: computer voice, 6 sentences, one clip per noise

## 2026-12-29
- SNR now uses speech_power (silent parts ignored). Results before this change are not comparable.
- 30 sentences, 390 tests: 30 critical errors in 360 noisy tests, 0 flips
- White noise 0 dB by type: command 6/10, stop 2/4, negation 3/10, warning 1/5
- Matched pairs only: command 4/6, negation 3/6
- Own voice test (only me, not evidence), 30 sentences, no noise:
  - TT01 laptop microphone: 11 of 30 critical errors
  - TT02 USB headphones: 8 of 30 critical errors
  - Computer voice: 0 of 30
- Failed with both microphones: ids 2, 7, 9, 20, 30
- 9 of 30 sentences gave a different result between the two recordings
- TT02 in chainsaw noise: "don't climb" became "climb" (10 dB), "stop work" became "prepare to work" (5 dB)
- Limit: one non-native speaker, one reading per microphone, recordings not checked by listening yet

## 2026-12-30
- Code supports two readings per sentence (UZ01_02_1.wav, UZ01_02_2.wav)
- Sentence list: 40 sentences, 11 stop commands
- Key rule: a word is a key only if losing it changes what the worker does, or where.
- Keys of ids 15 and 17 changed to follow the rule. Earlier results used the old keys.
- To do: ask mentor about ethics approval and two readings
## 2027-01-01
- Compared models on own voice (60 recordings, 780 tests each)
  - No noise: medium 19 of 60 critical, large-v3 21 of 60
  - All tests: medium 319 critical and 50 flips, large-v3 344 critical and 52 flips
- Bug fixed: "마세요" was not counted as a "don't" form. Flips recalculated with rescore.py.
- A bigger model did not reduce critical errors on my voice
- AI Hub 505 and 71479 may include Uzbek speakers, Korean nationals only
## 2027-01-02
- Built an online recorder (online/): one shared link, automatic speaker numbers, 2 readings per sentence
- Runs on my server in France, HTTPS, 16 kHz mono WAV, about 6 MB per person
- Test speakers (TT) read 4 sentences, real speakers read 40 sentences twice
- Tested on my phone: 7 recordings saved, downloaded and checked by listening
- Online test files are in data/online_test. Their TT01 and TT02 are NOT the same as the laptop TT01 and TT02.
- Not open yet: needs approval number and approved consent text in consent.json
