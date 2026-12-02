"""Synthesize a seamless loop of gentle rain on a window.

Everything is built on a circle of exactly LOOP_SECONDS: noise is shaped with a
circular FFT, intensity changes use whole-number cycles per loop, and the tails
of droplet sounds that run past the end are wrapped back to the start. So the
last sample flows straight into the first one, and the loop can be repeated
forever with no seam or click.

No recorded or downloaded sounds are used. Output: 48 kHz stereo 24-bit WAV.
"""
import argparse

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import oaconvolve

SR = 48000


def circ_shape_noise(rng, n, mag_fn):
    """White noise shaped by |H(f)| with a circular FFT (periodic by construction)."""
    spec = np.fft.rfft(rng.standard_normal(n).astype(np.float32))
    f = np.fft.rfftfreq(n, 1 / SR).astype(np.float32)
    spec *= mag_fn(f).astype(np.float32)
    out = np.fft.irfft(spec, n).astype(np.float32)
    del spec, f
    return out / out.std()


def hp(f, fc, order):
    return 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order))


def lp(f, fc, order):
    return 1 / np.sqrt(1 + (f / fc) ** (2 * order))


def control_curve(rng, n_samples, seconds, rate_hz, cutoff_hz):
    """Smooth random circular curve (mean 0, std 1) sampled at audio rate."""
    m = int(seconds * rate_hz)
    spec = np.fft.rfft(rng.standard_normal(m))
    f = np.fft.rfftfreq(m, 1 / rate_hz)
    spec *= np.exp(-0.5 * (f / cutoff_hz) ** 2)
    spec[0] = 0
    c = np.fft.irfft(spec, m)
    c /= c.std()
    # periodic interpolation to audio rate
    xp = np.arange(m + 1) / rate_hz
    fp = np.append(c, c[0])
    x = np.arange(n_samples, dtype=np.float64) / SR
    return np.interp(x, xp, fp).astype(np.float32)


def intensity_curve(rng, n, seconds):
    """Slow, gentle swells: whole numbers of cycles per loop, so it is periodic."""
    t = np.arange(n, dtype=np.float64) / seconds  # 0..1 over the loop
    env = np.ones(n)
    for cycles, depth in [(2, 0.10), (5, 0.07), (11, 0.05), (23, 0.03), (47, 0.02)]:
        env += depth * np.sin(2 * np.pi * (cycles * t + rng.random()))
    return env.astype(np.float32)


def poisson_events(rng, rate_fn_samples, base_rate, n):
    """Event positions (samples) from a time-varying Poisson process via thinning."""
    peak = base_rate * rate_fn_samples.max()
    count = rng.poisson(peak * n / SR)
    pos = np.sort(rng.integers(0, n, count))
    keep = rng.random(count) < (base_rate * rate_fn_samples[pos]) / peak
    return pos[keep]


def render_events(n, pos, amp, kernels, kernel_idx, pan):
    """Place kernels at positions (stereo, constant-power pan), wrapping tails."""
    out = np.zeros((2, n), dtype=np.float32)
    gl = np.cos(pan * np.pi / 2).astype(np.float32)
    gr = np.sin(pan * np.pi / 2).astype(np.float32)
    for k, kern in enumerate(kernels):
        sel = kernel_idx == k
        if not sel.any():
            continue
        for ch, g in enumerate((gl, gr)):
            imp = np.zeros(n, dtype=np.float32)
            np.add.at(imp, pos[sel], amp[sel] * g[sel])
            y = oaconvolve(imp, kern.astype(np.float32))
            out[ch] += y[:n]
            tail = y[n:]
            out[ch, : len(tail)] += tail  # wrap around: seamless loop
    return out


def tick_kernel(rng):
    """Tiny droplet hitting glass: short bright 'tik'."""
    n = int(0.015 * SR)
    t = np.arange(n) / SR
    f = rng.uniform(2200, 6000)
    tau = rng.uniform(0.0006, 0.0022)
    attack = 1 - np.exp(-t / 0.00012)
    k = np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau)
    k += 0.6 * rng.standard_normal(n) * np.exp(-t / (tau * 0.6))
    k += 0.3 * np.sin(2 * np.pi * f * 1.63 * t) * np.exp(-t / (tau * 0.5))
    k *= attack
    return k / np.abs(k).max()


def tap_kernel(rng):
    """Medium drop: a softer, rounder tap on the pane."""
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    f = rng.uniform(900, 2000)
    tau = rng.uniform(0.003, 0.008)
    attack = 1 - np.exp(-t / 0.0003)
    k = np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    k += 0.5 * np.sin(2 * np.pi * rng.uniform(160, 320) * t) * np.exp(-t / 0.012)
    k += 0.25 * rng.standard_normal(n) * np.exp(-t / 0.0015)
    k *= attack
    return k / np.abs(k).max()


def drip_kernel(rng):
    """Bigger drip onto the sill: low 'tock' with a little rising water 'plip'."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    f0 = rng.uniform(320, 650)
    k = np.sin(2 * np.pi * f0 * t) * np.exp(-t / rng.uniform(0.015, 0.03))
    f1 = rng.uniform(900, 1400)
    glide = f1 * (1 + 0.45 * (1 - np.exp(-t / 0.02)))
    phase = 2 * np.pi * np.cumsum(glide) / SR
    k += 0.45 * np.sin(phase) * np.exp(-t / rng.uniform(0.02, 0.04)) * (t > 0.004)
    k += 0.3 * rng.standard_normal(n) * np.exp(-t / 0.002)
    k *= 1 - np.exp(-t / 0.0006)
    return k / np.abs(k).max()


def rms(x):
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=1500.0)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--lufs", type=float, default=-20.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    n = int(round(a.seconds * SR))
    print(f"loop: {a.seconds:.0f}s, {n} samples/channel")

    inten = intensity_curve(rng, n, a.seconds)

    # 1) Steady rain hiss: broadband, gently rolled off at both ends, slightly
    #    correlated between channels so it is wide but mono-safe.
    def hiss_shape(f):
        pink = 1 / np.sqrt(np.maximum(f, 20) / 1000)
        bump = 1 + 0.6 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 2500) / 0.9) ** 2)
        return pink ** 0.55 * bump * hp(f, 180, 2) * lp(f, 6500, 2)

    common = circ_shape_noise(rng, n, hiss_shape)
    mix = np.zeros((2, n), dtype=np.float32)
    for ch in range(2):
        own = circ_shape_noise(rng, n, hiss_shape)
        hiss = 0.45 * common + 0.89 * own
        # micro texture: soft, irregular "breathing" of the rain wash
        tex = 1 + 0.08 * control_curve(rng, n, a.seconds, 50, 1.5) \
                + 0.04 * control_curve(rng, n, a.seconds, 50, 6.0)
        mix[ch] = hiss * inten * tex
        del own, hiss, tex
    del common
    hiss_rms = rms(mix)

    # 2) Low body: distant rain on roofs and street, very soft.
    def body_shape(f):
        return hp(f, 40, 2) * lp(f, 350, 2) / np.sqrt(np.maximum(f, 30) / 100)

    body_common = circ_shape_noise(rng, n, body_shape)
    for ch in range(2):
        body = 0.7 * body_common + 0.71 * circ_shape_noise(rng, n, body_shape)
        mix[ch] += hiss_rms * 0.35 * body * inten
        del body
    del body_common

    def events(rate, kernels, amp_sigma, rate_power):
        pos = poisson_events(rng, inten ** rate_power, rate, n)
        amp = rng.lognormal(0, amp_sigma, len(pos)).astype(np.float32)
        amp = np.minimum(amp, np.exp(2.2 * amp_sigma))  # no freak-loud events
        idx = rng.integers(0, len(kernels), len(pos))
        pan = np.clip(rng.normal(0.5, 0.22, len(pos)), 0.02, 0.98)
        return render_events(n, pos, amp, kernels, idx, pan), len(pos)

    # 3) Lots of tiny droplet ticks on the glass.
    ticks, n_ticks = events(140, [tick_kernel(rng) for _ in range(12)], 0.55, 1.6)
    mix += ticks * (hiss_rms * 0.55 / rms(ticks))
    del ticks

    # 4) Medium drops: rounder taps.
    taps, n_taps = events(9, [tap_kernel(rng) for _ in range(8)], 0.5, 1.8)
    mix += taps * (hiss_rms * 0.30 / rms(taps))
    del taps

    # 5) Occasional bigger drips (random ones + a lazy "gutter" drip that comes
    #    and goes). Level is set by peak so they stay gentle.
    drips_k = [drip_kernel(rng) for _ in range(6)]
    pos_r = poisson_events(rng, inten, 0.12, n)
    gutter = []
    t = rng.uniform(0, 30)
    while t < a.seconds:
        # active for a while, then quiet for a while
        burst_len, gap = rng.uniform(40, 120), rng.uniform(60, 200)
        period = rng.uniform(2.2, 4.5)
        tt = t
        while tt < min(t + burst_len, a.seconds):
            gutter.append(tt)
            tt += period * rng.uniform(0.85, 1.2)
        t += burst_len + gap
    pos_g = (np.array(gutter) * SR).astype(np.int64) % n
    pos = np.concatenate([pos_r, pos_g])
    amp = np.concatenate([rng.uniform(0.4, 1.0, len(pos_r)),
                          rng.uniform(0.25, 0.55, len(pos_g))]).astype(np.float32)
    idx = np.concatenate([rng.integers(0, 6, len(pos_r)),
                          np.full(len(pos_g), 0)])  # gutter drip: same spot, same voice
    pan = np.concatenate([rng.uniform(0.1, 0.9, len(pos_r)),
                          np.full(len(pos_g), 0.72)]).astype(np.float32)
    drips = render_events(n, pos, amp, drips_k, idx, pan)
    mix += drips * (hiss_rms * 2.0 / np.abs(drips).max())
    del drips
    print(f"events: {n_ticks} ticks, {n_taps} taps, {len(pos_r)} drips, {len(pos_g)} gutter drips")

    # 6) Final gentle tone: soften the very top end for sleep listening (circular).
    for ch in range(2):
        spec = np.fft.rfft(mix[ch])
        f = np.fft.rfftfreq(n, 1 / SR)
        spec *= (lp(f, 9000, 1) * hp(f, 30, 2)).astype(np.complex64)
        mix[ch] = np.fft.irfft(spec, n)
        del spec, f

    # Loudness to target, then a soft safety limiter for any rare peak.
    meter = pyln.Meter(SR)
    loud = meter.integrated_loudness(mix.T)
    mix *= np.float32(10 ** ((a.lufs - loud) / 20))
    ceiling = 10 ** (-2.0 / 20)  # sample ceiling leaves room for inter-sample peaks
    knee = 0.7 * ceiling
    over = np.abs(mix) > knee
    if over.any():
        x = np.abs(mix[over])
        mix[over] = np.sign(mix[over]) * (knee + (ceiling - knee) * np.tanh((x - knee) / (ceiling - knee)))
    loud2 = meter.integrated_loudness(mix.T)
    print(f"loudness: {loud2:.2f} LUFS, sample peak {20*np.log10(np.abs(mix).max()):.2f} dBFS, "
          f"limited samples: {int(over.sum())}")

    sf.write(a.out, mix.T, SR, subtype="PCM_24")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
