import whisper
from gtts import gTTS



def transcribe(model, audio_path):
    result = model.transcribe(audio_path, task = "transcribe", language = 'ko', temperature=0)
    return result['text']


if __name__ == "__main__":
    correct = "기계 켜지 마세요"
    audio_path = 'test.mp3'


    gTTS(correct, lang = 'ko').save(audio_path)
    model = whisper.load_model('medium')
    text = transcribe(model, audio_path)

    print("Correct:", correct)
    print("Whisper:", text)