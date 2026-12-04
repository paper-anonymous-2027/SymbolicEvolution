from itertools import combinations

import numpy as np


def state_library(name, values):
    magnitude = np.abs(values)
    source = name if np.all(values >= 0) else f"abs({name})"
    logged = np.log1p(magnitude)
    return [(name, values), (f"{name}**2", values**2), (f"{name}**3", values**3),
            (f"{source}**(1/3)", magnitude**(1/3)), (f"sqrt({source})", np.sqrt(magnitude)),
            (f"sin({name})", np.sin(values)), (f"cos({name})", np.cos(values)),
            (f"log(1 + {source})", logged), (f"sin(log(1 + {source}))", np.sin(logged)),
            (f"{name} * exp(-abs({name}))", values * np.exp(-magnitude))]


def dynamics_library(time, timestamps, states):
    entries = [("1", np.ones_like(timestamps)), (time, timestamps),
               (f"sin({time})", np.sin(timestamps)), (f"cos({time})", np.cos(timestamps))]
    for name, values in states:
        entries.extend(state_library(name, values))
    for (name, values), (other, companion) in combinations(states, 2):
        entries.extend(((f"{name} * {other}", values * companion),
                        (f"{name} * abs({other})**(1/3)", values * np.cbrt(np.abs(companion))),
                        (f"{other} * abs({name})**(1/3)", companion * np.cbrt(np.abs(values))),
                        (f"{name} * exp(-abs({other}))", values * np.exp(-np.abs(companion))),
                        (f"{other} * exp(-abs({name}))", companion * np.exp(-np.abs(values)))))
    usable = [(name, values) for name, values in entries if np.isfinite(values).all() and np.linalg.norm(values) > 0]
    return usable


def candidate_subsets(matrix, target):
    beam = [()]
    names = range(matrix.shape[1])
    for _ in range(min(4, len(names))):
        subsets = {tuple(sorted((*parent, candidate))) for parent in beam for candidate in names if candidate not in parent}
        ranked = []
        for subset in sorted(subsets):
            terms = matrix[:, subset]
            coefficients = np.linalg.lstsq(terms, target, rcond=None)[0]
            residual = terms @ coefficients - target
            ranked.append((float(residual @ residual), subset))
        ranked.sort()
        beam = [subset for _, subset in ranked[:24]]
        for error, subset in ranked[:3]:
            if error / len(target) < 1e-8:
                yield subset


def dynamics_proposals(data, target, descriptions):
    text = descriptions[target].casefold()
    if not any(term in text for term in ("rate", "acceleration", "time derivative")):
        return []
    times = [name for name in data if name != target and descriptions[name].casefold().strip(" .") == "time"]
    if len(times) != 1:
        return []
    time = times[0]
    states = [(name, values) for name, values in data.items() if name not in (target, time)]
    if not 1 <= len(states) <= 2:
        return []
    y = data[target]
    scale = float(np.median(np.abs(y)))
    if scale == 0:
        return []
    library = dynamics_library(time, data[time], states)
    weighted = np.column_stack([values for _, values in library]) / (scale + np.abs(y[:, None]))
    observed = y / (scale + np.abs(y))
    sample = np.random.default_rng(42).choice(len(y), min(len(y), 768), replace=False)
    proposals = []
    for subset in candidate_subsets(weighted[sample], observed[sample]):
        terms = weighted[:, subset]
        coefficients = np.linalg.lstsq(terms, observed, rcond=None)[0]
        loss = float(np.mean((terms @ coefficients - observed)**2))
        if loss < 1e-8:
            formula = " + ".join(f"({float(coefficient)!r} * ({library[index][0]}))"
                                 for index, coefficient in zip(subset, coefficients, strict=True))
            criterion = len(y) * np.log(max(loss, np.finfo(float).tiny)) + len(subset) * np.log(len(y))
            proposals.append((criterion, loss, formula))
    proposals.sort()
    if not proposals:
        return []
    return [{"formula": formula, "train_screen_loss": loss, "family": "state_dependent_additive"}
            for criterion, loss, formula in proposals[:3] if criterion <= proposals[0][0] + 2]
