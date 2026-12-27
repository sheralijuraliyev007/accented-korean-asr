import numpy as np

def power(x):
    return np.mean(x ** 2)

def add_noise(speech, noise, snr_db):
    noise = np.resize(noise, len(speech))
    target = power(speech) / (10 ** (snr_db/ 10))
    scale = np.sqrt(target/ power(noise))
    return speech +scale * noise


if __name__ == "__main__":
    rng  = np.random.default_rng(0)
    speech = rng.normal(size=16000)
    noise = rng.normal(size = 20000) * 3
    


    for snr_db in [20, 10, 5, 0]:
        mixed = add_noise(speech,noise, snr_db)
        added = mixed - speech
        measured = 10 * np.log10(power(speech)/ power(added)) 
        print(snr_db, round(measured, 2))
