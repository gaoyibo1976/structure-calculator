import numpy as np

CONC_DELTA = {
    15: 0.21, 20: 0.18, 25: 0.16, 30: 0.14, 35: 0.13, 40: 0.12,
    45: 0.11, 50: 0.10, 55: 0.09, 60: 0.08, 65: 0.07, 70: 0.07,
    75: 0.07, 80: 0.07
}

δ = np.interp(18, list[int](CONC_DELTA), list(CONC_DELTA.values()))
print(δ)