import librosa, numpy as np, sys
y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
print("librosa tempo", tempo)
S = np.abs(librosa.stft(y, n_fft=2048, hop_length=256))
f = librosa.fft_frequencies(sr=sr, n_fft=2048)
low = S[f < 150].sum(0); t = librosa.frames_to_time(np.arange(len(low)), sr=sr, hop_length=256)
on = np.maximum(0, np.diff(low, prepend=low[0]))
P0 = 60/float(np.atleast_1d(tempo)[0]); best=None
for P in np.arange(P0*0.98, P0*1.02, 0.0005):
    for ph in np.arange(0, P, 0.005):
        g = np.arange(ph, t[-1], P); idx = np.searchsorted(t, g).clip(0, len(on)-1)
        s = on[idx].sum()
        if best is None or s > best[0]: best=(s,P,ph)
_,P,ph=best; print("P %.4f bpm %.3f phase %.3f"%(P,60/P,ph))
# energy per bar (4 beats)
rms = librosa.feature.rms(y=y, hop_length=256)[0]
lowE = low
for b in range(0, int(t[-1]/P)-1, 4):
    a,c = ph+b*P, ph+(b+4)*P
    m=(t>=a)&(t<c); print("beat %3d t=%6.2f  rms %.3f low %.1f"%(b,a,rms[m].mean(),lowE[m].mean()))
