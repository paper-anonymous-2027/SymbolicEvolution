from itertools import combinations, combinations_with_replacement, product

import numpy as np
from sr_harness_engine.expression import Binary, Number

from compositional_probe import propose_compositions


def screen(data, target):
    rng = np.random.default_rng(42)
    y = data[target]
    indices = rng.choice(len(y), min(768, len(y)), replace=False)
    y = y[indices]
    columns = [(name, values[indices]) for name, values in data.items() if name != target]
    columns = sorted(columns, key=lambda item: -alignment(np.abs(y), np.abs(item[1])))[:8]
    unit = ("1", np.ones_like(y))
    vectors = [unit, *columns, *(multiply(left, right) for left, right in combinations_with_replacement(columns, 2))]
    ratios = [divide(left, right) for left, right in product(vectors, repeat=2) if left[0] != right[0]]
    squares = [(f"{name}**2", value**2) for name, value in columns]
    sums = [(f"({left[0]} + {right[0]})", left[1] + right[1]) for left, right in combinations(squares, 2)]
    trig = [(f"({a} * cos({b}))", va * np.cos(vb)) for (a, va), (b, vb) in product(columns, repeat=2)]
    bases = [(name, value) for name, value in (*vectors, *ratios, *sums, *trig) if usable(value)]
    if not bases:
        return []
    matrix = np.stack([value for _, value in bases])
    basis_norm = np.linalg.norm(matrix, axis=1)
    scales = [unit, *columns, *(divide(left, right) for left, right in product(columns, repeat=2) if left[0] != right[0])]
    checks = comparisons(y, scales)
    if not checks:
        return sort_proposals(propose_compositions(y, columns, vectors, scales, bases))
    observations = np.stack([observed for _, observed, _ in checks])
    observed_norm = np.linalg.norm(observations, axis=1)
    correlation = (observations / observed_norm[:, None]) @ (matrix / basis_norm[:, None]).T
    errors = np.maximum(0.0, 1.0 - correlation**2)
    residual_scale = np.median(np.abs(y)) + np.abs(y) + np.finfo(float).tiny
    proposed = []
    for row, col in zip(*np.where(errors < 1e-8)):
        expression, _, family = checks[row]
        term, values = bases[col]
        coefficient = float(correlation[row, col] * observed_norm[row] / basis_norm[col])
        nearest = round(coefficient)
        if nearest != 0 and np.isclose(coefficient, nearest, atol=1e-8, rtol=2e-6):
            coefficient = nearest
        predicted = reconstruct(expression, family, coefficient, term, values)
        if usable(predicted[1]):
            score = float(np.mean(np.square((predicted[1] - y) / residual_scale)))
            if np.isfinite(score) and score < 1e-8:
                proposed.append((score, predicted[0], family))
    new = propose_compositions(y, columns, vectors, scales, bases)
    return (sort_proposals(proposed) + sort_proposals(new))[:6]


def sort_proposals(rows):
    rows.sort(key=lambda row: (len(row[1]), row[0], row[1]))
    return list({formula: {"formula": formula, "train_screen_loss": score, "family": family}
                 for score, formula, family in rows}.values())[:6]


def multiply(left, right):
    return f"({left[0]} * {right[0]})", left[1] * right[1]


def divide(left, right):
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        return f"({left[0]} / {right[0]})", left[1] / right[1]


def alignment(y, x):
    y = y - y.mean()
    x = x - x.mean()
    norm = np.linalg.norm(y) * np.linalg.norm(x)
    return abs(np.dot(y, x)) / norm if norm > 0 else 0.0


def usable(values):
    return bool(np.isfinite(values).all() and np.any(values) and np.max(np.abs(values)) < 1e100)


def comparisons(y, scales):
    checks = []
    sign = 1 if np.all(y >= 0) else -1 if np.all(y <= 0) else None
    for name, values in scales:
        if not usable(values):
            continue
        if sign is not None:
            checks.append(((name, values, sign), values**2 - y**2, "square_difference"))
            if np.all(values != 0):
                checks.append(((name, values, sign), 1 - (y / values) ** 2, "scaled_root"))
        if np.all(y != 0):
            checks.append(((name, values, 1), values / y - 1, "reciprocal"))
    return [check for check in checks if usable(check[1])]


def reconstruct(scale, family, coefficient, term, values):
    name, numbers, sign = scale
    correction = term if coefficient == 1 else f"({coefficient!r} * {term})"
    prefix = "-" if sign < 0 else ""
    with np.errstate(invalid="ignore", over="ignore", divide="ignore"):
        if family == "square_difference":
            return f"{prefix}sqrt({name}**2 - {correction})", sign * np.sqrt(numbers**2 - coefficient * values)
        if family == "scaled_root":
            return f"{prefix}abs({name}) * sqrt(1 - {correction})", sign * np.abs(numbers) * np.sqrt(1 - coefficient * values)
        return f"{name} / (1 + {correction})", numbers / (1 + coefficient * values)


def additive_terms(expression, sign=1):
    if isinstance(expression, Binary) and expression.operator in ("+", "-"):
        yield from additive_terms(expression.left, sign)
        yield from additive_terms(expression.right, sign if expression.operator == "+" else -sign)
    else:
        yield sign, expression


def refit_repeated_term(expression, data, target):
    terms = list(additive_terms(expression))
    scaled = [(index, term.right if isinstance(term.left, Number) else term.left)
              for index, (_, term) in enumerate(terms) if isinstance(term, Binary) and term.operator == "*"
              and (isinstance(term.right, Number) != isinstance(term.left, Number))]
    for (_, first), (_, second) in combinations(scaled, 2):
        if first != second:
            continue
        indices = {index for index, term in scaled if term == first}
        residual = data[target].copy()
        base = Number(0)
        for index, (sign, term) in enumerate(terms):
            if index not in indices:
                residual -= sign * term.eval(data)
                base = Binary("+" if sign > 0 else "-", base, term)
        values = np.asarray(first.eval(data), dtype=float)
        if values.shape == residual.shape and usable(values) and np.isfinite(residual).all():
            coefficient = float(np.dot(values, residual) / np.dot(values, values))
            if np.isfinite(coefficient):
                return Binary("+", base, Binary("*", Number(coefficient), first))
    return None
