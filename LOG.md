## 2026-12-28
- Model: Whisper medium, temperature 0
- Data: 6 gTTS sentences, white noise, clean/20/10/5/0 dB
- Result: critical errors only at 0 dB (3 of 6), CER 0.36, flip 0
- Problem: output changed between runs with default temperature
- Output changed between runs. Likely cause: gTTS made new audio each time. Fixed by reusing the files.