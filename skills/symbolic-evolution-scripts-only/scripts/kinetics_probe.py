from itertools import combinations

import numpy as np
from scipy.optimize import minimize_scalar


RATE_MAGNITUDES = np.geomspace(0.125, 64, 48)
RATE_GRID = np.concatenate((-RATE_MAGNITUDES[::-1], RATE_MAGNITUDES))
INTEGER_POWERS = ((0, "0"), (1, "1"), (2, "2"), (3, "3"))
FRACTIONAL_POWERS = ((1 / 3, "(1/3)"), (1 / 2, "(1/2)"), (2 / 3, "(2/3)"), (3 / 2, "(3/2)"))


def basis_for(variable, values):
    powers = (*INTEGER_POWERS, *FRACTIONAL_POWERS) if np.all(values >= 0) else INTEGER_POWERS
    functions = [("1" if power == 0 else variable if power == 1 else f"{variable}**{source}", values**power)
                 for power, source in powers]
    return [(name, feature) for name, feature in functions if np.isfinite(feature).all() and np.linalg.norm(feature) > 0]


def fit_rate_law(y, time_name, timestamps, state_name, state):
    origin = float(np.min(timestamps))
    span = float(np.max(timestamps) - origin)
    observed_scale = float(np.median(np.abs(y)))
    if span == 0 or observed_scale == 0:
        return []
    time = (timestamps - origin) / span
    features = basis_for(state_name, state)
    if len(features) < 2:
        return []
    weight = 1 / (observed_scale + np.abs(y))
    target = y * weight
    weighted = [(name, values * weight) for name, values in features]
    exponentials = np.exp(np.outer(RATE_GRID, time))
    choices = []
    for baseline in combinations(weighted, 2):
        a, b = (term[1] for term in baseline)
        base = np.column_stack((a, b))
        orthogonal, triangular = np.linalg.qr(base, mode="reduced")
        if min(np.abs(np.diag(triangular))) < 1e-10:
            continue
        residual = target - orthogonal @ (orthogonal.T @ target)
        null_loss = float(residual @ residual)
        for modulation, values in weighted:
            def loss(rate):
                predictor = values * np.exp(rate * time)
                predictor -= orthogonal @ (orthogonal.T @ predictor)
                scale = float(predictor @ predictor)
                if not np.isfinite(scale) or scale == 0:
                    return null_loss
                correction = (predictor @ residual) / scale
                remaining = residual - correction * predictor
                return float(remaining @ remaining)

            predictors = exponentials * values
            predictors -= (predictors @ orthogonal) @ orthogonal.T
            norms = np.einsum("ij,ij->i", predictors, predictors)
            grid_losses = null_loss - (predictors @ residual)**2 / np.where(norms > 0, norms, np.inf)
            left = np.r_[np.inf, grid_losses[:-1]]
            right = np.r_[grid_losses[1:], np.inf]
            minima = np.flatnonzero((grid_losses <= left) & (grid_losses <= right))
            solutions = [minimize_scalar(loss, method="bounded", options={"xatol": 1e-10},
                         bounds=(RATE_GRID[max(index - 1, 0)], RATE_GRID[min(index + 1, len(RATE_GRID) - 1)])) for index in minima]
            result = min(solutions, key=lambda item: item.fun)
            if not result.success or result.fun / len(y) >= 1e-8:
                continue
            rate = float(result.x)
            fitted_matrix = np.column_stack((base, values * np.exp(rate * time)))
            fitted = np.linalg.lstsq(fitted_matrix, target, rcond=None)[0]
            terms = [f"({float(coefficient)!r} * ({name}))" for coefficient, (name, _) in zip(fitted[:2], baseline, strict=True)]
            decay = rate / span
            terms.append(f"({float(fitted[2])!r} * ({modulation}) * exp({decay!r} * ({time_name} - {origin!r})))")
            choices.append((float(result.fun / len(y)), " + ".join(terms)))
    choices.sort()
    return [{"formula": formula, "train_screen_loss": loss, "family": "state_with_exponential_time"} for loss, formula in choices[:3]]


def rate_proposals(data, target, descriptions):
    meaning = descriptions[target].casefold()
    if "rate of change" not in meaning and "time derivative" not in meaning:
        return []
    times = [name for name in data if name != target and descriptions[name].casefold().strip(" .") == "time"]
    if len(times) != 1:
        return []
    time = times[0]
    states = [name for name in data if name not in (time, target)]
    if not 1 <= len(states) <= 2:
        return []
    y = data[target]
    result = [candidate for state in states for candidate in fit_rate_law(y, time, data[time], state, data[state])]
    return sorted(result, key=lambda row: row["train_screen_loss"])[:3]
