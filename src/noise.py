import numpy as np

def power(x):
    return np.mean(x ** 2)

def add_noise(speech, noise, snr_db):
    noise = np.resize(noise, len(speech))
    target = speech_power(speech) / (10**(snr_db/10))
    scale = np.sqrt(target/ power(noise))
    return speech +scale * noise



def speech_power(x, frame=320):
    n = len(x) // frame
    frames = x[:n * frame].reshape(n, frame)
    p = np.mean(frames ** 2, axis=1)
    active = p > .01 * p.max()
    return p[active].mean()


if __name__ == "__main__":
    rng  = np.random.default_rng(0)
    speech = rng.normal(size=16000)
    noise = rng.normal(size = 20000) * 3
    silent = np.concatenate([speech, np.zeros(16000)])   # add 1 second of silence
    print("power:", power(speech), power(silent))
    print("speech_power:", speech_power(speech), speech_power(silent))
    


    for snr_db in [20, 10, 5, 0]:
        mixed = add_noise(speech,noise, snr_db)
        added = mixed - speech
        measured = 10 * np.log10(power(speech)/ power(added)) 
        print(snr_db, round(measured, 2))
