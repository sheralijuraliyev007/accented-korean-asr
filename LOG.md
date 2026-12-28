## 2026-12-28
- Model: Whisper medium, temperature 0
- Data: 6 gTTS sentences, white noise, clean/20/10/5/0 dB
- Result: critical errors only at 0 dB (3 of 6), CER 0.36, flip 0
- Problem: output changed between runs with default temperature
- Output changed between runs. Likely cause: gTTS made new audio each time. Fixed by reusing the files.
- Noise test: engine and chainsaw (1 ESC-50 clip each), 78 results
- Critical errors: 0 of 6 for both at 0 dB, 3 of 6 for white noise
- Checked by ear: engine noise is clearly audible at 0 dB
- Limit: computer voice, 6 sentences, one clip per noise
## 2026-12-29
- SNR now uses speech_power (silent parts ignored). Results before this change are not comparable.