"""
RS-steganalyse - symmetri-version (Fridrich, Goljan & Du, 2001)
==============================================================
Detekterer LSB-indlejring i et PNG-billede ved at maale SYMMETRIEN
mellem maske M og maske -M.

Kerneideen:
  I et rent billede gaelder    R_M ~ R_-M   og   S_M ~ S_-M   (symmetri).
  LSB-indlejring BRYDER denne symmetri. Jo stoerre bruddet er,
  jo mere data er indlejret. Denne kode maaler bruddet.

Trinene (alt er i denne ene fil):
  1. Del billedet i lige store grupper af 4 nabopixels (pr. farvekanal).
  2. Diskriminationsfunktion:  f(G) = |x2-x1| + |x3-x2| + |x4-x3|
  3. Flip-operationer:  F1 (normal LSB-flip), F-1 (shiftet flip).
  4. Maske M = [0, 1, 1, 0]  og negativ maske -M = [0, -1, -1, 0].
  5. Tael Regular (f stiger) og Singular (f falder) under M og -M.
  6. Sammenlign R_M med R_-M og S_M med S_-M -> symmetri-bruddet.

Virker paa tabsfrie formater (PNG, BMP), da kun pixelvaerdierne bruges.

Brug:  python3 rs_analyse.py <billede.png>
"""

import numpy as np
from PIL import Image

MASK = [0, 1, 1, 0]      # standardmasken fra artiklen


# ------------------------------------------------------------------
# 1) Flip-operationerne
# ------------------------------------------------------------------

def F1(x):
    """Normal LSB-flip: toggl sidste bit (0<->1, 2<->3, ...)."""
    return np.bitwise_xor(x.astype(np.int16), 1)

def Fm1(x):
    """Shiftet flip:  F-1(x) = F1(x+1) - 1."""
    return np.bitwise_xor((x.astype(np.int16) + 1), 1) - 1


# ------------------------------------------------------------------
# 2) Diskriminationsfunktionen
# ------------------------------------------------------------------

def discrimination(groups):
    """f(G) for hver gruppe (raekke af 4 pixels): sum af abs. naboforskelle."""
    return np.abs(np.diff(groups.astype(np.int16), axis=1)).sum(axis=1)


# ------------------------------------------------------------------
# 3) Anvend masken paa grupperne
# ------------------------------------------------------------------

def apply_mask(groups, mask):
    """F1 hvor m=1, F-1 hvor m=-1, intet hvor m=0."""
    g = groups.astype(np.int16).copy()
    for i, m in enumerate(mask):
        if m == 1:
            g[:, i] = F1(g[:, i])
        elif m == -1:
            g[:, i] = Fm1(g[:, i])
    return g


# ------------------------------------------------------------------
# 4) Tael Regular / Singular for een kanal under een maske
# ------------------------------------------------------------------

def count_RS(channel, mask):
    """Del kanalen i lige store grupper af 4 og returner (R%, S%)."""
    flat = channel.flatten()
    n = (len(flat) // 4) * 4                  # lige store grupper
    groups = flat[:n].reshape(-1, 4)
    f_before = discrimination(groups)
    f_after  = discrimination(apply_mask(groups, mask))
    total = len(groups)
    R = np.count_nonzero(f_after > f_before) / total * 100.0   # f steg
    S = np.count_nonzero(f_after < f_before) / total * 100.0   # f faldt
    return R, S


# ------------------------------------------------------------------
# 5) Maal R_M, S_M, R_-M, S_-M over billedets farvekanaler
# ------------------------------------------------------------------

def measure(arr):
    """Gennemsnitlige R_M, S_M, R_-M, S_-M over kanalerne."""
    mask_pos = MASK
    mask_neg = [-m for m in MASK]
    chans = [arr[:, :, c] for c in range(arr.shape[2])] if arr.ndim == 3 else [arr]
    RM = SM = RmM = SmM = 0.0
    for ch in chans:
        rM, sM   = count_RS(ch, mask_pos)
        rmM, smM = count_RS(ch, mask_neg)
        RM += rM; SM += sM; RmM += rmM; SmM += smM
    k = len(chans)
    return RM/k, SM/k, RmM/k, SmM/k


# ------------------------------------------------------------------
# 6) Rapport - baseret udelukkende paa symmetrien
# ------------------------------------------------------------------

def analyse(sti):
    """Analyser et PNG-billede og rapporter symmetrien mellem M og -M."""
    arr = np.array(Image.open(sti).convert("RGB"))
    RM, SM, RmM, SmM = measure(arr)

    gap_R = abs(RM - RmM)     # |R_M - R_-M|
    gap_S = abs(SM - SmM)     # |S_M - S_-M|
    gap   = gap_R + gap_S     # samlet symmetri-brud

    print(f"RS-analyse (gruppe-gaps) af: {sti}")
    print("-" * 48)
    print("Raa taellinger:")
    print(f"   R_M  = {RM:7.3f} %      R_-M = {RmM:7.3f} %")
    print(f"   S_M  = {SM:7.3f} %      S_-M = {SmM:7.3f} %")
    print("-" * 48)
    print("Gruppe-gaps:")
    print(f"   gap_R = |R_M - R_-M| = {gap_R:7.3f}")
    print(f"   gap_S = |S_M - S_-M| = {gap_S:7.3f}")
    print(f"   samlet gap           = {gap:7.3f}")
    print("-" * 48)

    return RM, SM, RmM, SmM, gap_R, gap_S, gap


if __name__ == "__main__":
    import sys
    billeder = sys.argv[1:]
    if not billeder:
        print("Brug: python3 rs_analyse.py <billede.png> [flere.png ...]")
        sys.exit()

    resultater = []
    for sti in billeder:
        RM, SM, RmM, SmM, gap_R, gap_S, gap = analyse(sti)
        resultater.append((sti, gap_R, gap_S, gap))
        print()

    # kort oversigt naar man koerer flere billeder (fx forskellige rater)
    if len(resultater) > 1:
        print("=" * 56)
        print("OVERSIGT (gruppe-gaps):")
        print(f"{'billede':24s} {'gap_R':>8} {'gap_S':>8} {'samlet':>8}")
        for sti, gR, gS, gap in resultater:
            navn = sti.split('/')[-1]
            print(f"{navn:24s} {gR:8.3f} {gS:8.3f} {gap:8.3f}")