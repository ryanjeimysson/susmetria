"""Gera uma trilha de fundo leve e original (pad + arpejo suave), sem licença de terceiros.
Uso: python musica.py public/musica.wav 60   (precisa de numpy)
"""
import sys, wave
import numpy as np

SR = 48000
saida, segs = sys.argv[1], float(sys.argv[2])
t_total = int(SR * segs)
BPM = 84
batida = 60 / BPM
compasso = 4 * batida

# progressão I–vi–IV–V em Dó (frequências em Hz)
def nota(n):  # n = semitons a partir do Lá 440
    return 440 * 2 ** (n / 12)
C, Am, F, G = [-9, -5, -2], [-12, -9, -5], [-16, -12, -9], [-14, -10, -7]
acordes = [C, Am, F, G]

audio = np.zeros(t_total)
t = np.arange(t_total) / SR

# pad: senoides suaves com leve vibrato, crossfade entre acordes
for i in range(int(segs / compasso) + 1):
    ini = i * compasso
    a, b = int(ini * SR), min(t_total, int((ini + compasso + 1.0) * SR))
    if a >= t_total:
        break
    tt = t[a:b] - ini
    env = np.minimum(1, tt / 1.2) * np.minimum(1, np.maximum(0, (compasso + 1.0 - tt) / 1.0))
    for n in acordes[i % 4]:
        f = nota(n)
        for det in (-0.6, 0.6):
            audio[a:b] += 0.05 * env * np.sin(2 * np.pi * (f + det) * tt + 0.3 * np.sin(2 * np.pi * 0.2 * tt))
    # baixo
    audio[a:b] += 0.07 * env * np.sin(2 * np.pi * nota(acordes[i % 4][0] - 12) * tt)

# arpejo tipo "pluck" em colcheias, oitava acima
passo = batida / 2
k = 0
while k * passo < segs:
    ini = k * passo
    ac = acordes[int(ini // compasso) % 4]
    n = ac[[0, 1, 2, 1][k % 4]] + 12
    a = int(ini * SR)
    b = min(t_total, a + int(1.2 * SR))
    tt = t[a:b] - ini
    env = np.exp(-tt * 4) * np.minimum(1, tt / 0.005)
    audio[a:b] += 0.035 * env * (np.sin(2 * np.pi * nota(n) * tt) + 0.3 * np.sin(4 * np.pi * nota(n) * tt))
    k += 1

# fade in/out e normalização
fade = np.minimum(1, t / 2.0) * np.minimum(1, (segs - t) / 2.5)
audio *= fade
audio /= np.max(np.abs(audio)) + 1e-9
audio *= 0.9
pcm = (audio * 32767).astype(np.int16)
with wave.open(saida, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("ok", saida)
