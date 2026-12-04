from fractions import Fraction
from itertools import combinations, combinations_with_replacement, product

import numpy as np


def coefficient(value):
    nearest = float(Fraction(float(value)).limit_denominator(8))
    return nearest if np.isclose(value, nearest, rtol=2e-5, atol=2e-6) else float(value)


def propose_compositions(y, columns, vectors, scales, bases):
    denominator = np.median(np.abs(y)) + np.abs(y) + np.finfo(float).tiny
    suggestions = []

    def accept(formula, predictions, family):
        if np.isfinite(predictions).all():
            loss = float(np.mean(((predictions - y) / denominator) ** 2))
            if loss < 1e-8:
                suggestions.append((loss, formula, family))

    with np.errstate(over="ignore", divide="ignore", invalid="ignore", under="ignore"):
        balances(y, columns, vectors, scales, accept)
        monomials(y, columns, accept)
        inverse_hyperbolic(y, columns, scales, bases, accept)
        quadratic_balances(y, columns, vectors, accept)
        inverse_affine(y, columns, bases, accept)
    return suggestions


def balances(y, columns, vectors, scales, accept):
    simple = list(vectors[1:])
    simple.extend((f"{name}**2", values**2) for name, values in vectors[len(columns) + 1:] if values.shape == y.shape)
    simple.extend(scales[len(columns) + 1:])
    features = [(name, values) for name, values in simple if np.isfinite(values).all() and 0 < np.std(values) < 1e100]
    if not features:
        return
    matrix = np.column_stack([values for _, values in features])
    centered = matrix - matrix.mean(axis=0)
    centered /= np.linalg.norm(centered, axis=0)
    pair_left, pair_right = np.triu_indices(len(features), 1)
    cross = (centered.T @ centered)[pair_left, pair_right]
    pair_scale = np.where(1 - cross**2 > 1e-10, 1 - cross**2, np.inf)
    ones = np.ones_like(y)
    for name, scale in [*scales, *vectors[len(columns) + 1:]]:
        if np.any(scale == 0):
            continue
        for power in (1, 2, -2):
            if power < 0 and np.any(y == 0):
                continue
            target = (scale / y) ** 2 if power < 0 else (y * scale) ** power
            if np.linalg.norm(target) == 0 or not np.isfinite(target).all():
                continue
            if power != 1 and np.any(y < 0) and np.any(y > 0):
                continue
            if power < 0 and len(pair_left):
                correlations = centered.T @ (target - target.mean())
                left, right = correlations[pair_left], correlations[pair_right]
                best = int(np.argmax((left**2 + right**2 - 2 * cross * left * right) / pair_scale))
                pair = [int(pair_left[best]), int(pair_right[best])]
                values = matrix[:, pair]
                fitted = np.linalg.lstsq(np.column_stack((ones, values)), target, rcond=None)[0]
                direction = -1 if fitted[1] * fitted[2] < 0 else 1
                if np.isclose(fitted[1], direction * fitted[2], rtol=1e-5, atol=1e-8):
                    combined = values[:, 0] + direction * values[:, 1]
                    separated = np.abs(combined) > np.finfo(float).eps
                    if np.any(separated):
                        weight = float(np.median(target[separated] / combined[separated]))
                        a, b = (features[index][0] for index in pair)
                        sign = -1 if np.all(y <= 0) else 1
                        prefix = "-" if sign < 0 else ""
                        operator = "-" if direction < 0 else "+"
                        accept(f"{prefix}abs({name}) / sqrt({weight!r} * ({a} {operator} {b}))",
                               sign * np.abs(scale) / np.sqrt(weight * combined), "reciprocal_signed_pair")
            remaining = target - target.mean()
            selected = []
            for _ in range(min(3, len(features))):
                scores = np.abs(centered.T @ remaining)
                scores[selected] = -1
                selected.append(int(scores.argmax()))
                columns_fit = np.column_stack((ones, matrix[:, selected]))
                fitted = np.linalg.lstsq(columns_fit, target, rcond=None)[0]
                remaining = target - columns_fit @ fitted
                simple_coefficients = np.array([coefficient(value) for value in fitted])
                rhs = " + ".join(f"({float(value)!r} * {term})" for value, term in
                                 zip(simple_coefficients, ("1", *(features[i][0] for i in selected)), strict=True) if value)
                if not rhs:
                    continue
                predicted = columns_fit @ simple_coefficients
                sign = -1 if np.all(y <= 0) else 1
                prefix = "-" if sign < 0 else ""
                if power == 1:
                    accept(f"({rhs}) / {name}", predicted / scale, "linear_balance")
                elif power == 2:
                    accept(f"{prefix}sqrt({rhs}) / abs({name})", sign * np.sqrt(predicted) / np.abs(scale), "squared_balance")
                else:
                    accept(f"{prefix}abs({name}) / sqrt({rhs})", sign * np.abs(scale) / np.sqrt(predicted), "reciprocal_squared_balance")


def model_monomial(target, variables, factors, submit):
    if any(np.any(values == 0) for _, values in (*variables, *factors)) or np.any(target == 0):
        return
    inputs = [*variables, *factors]
    matrix = np.column_stack([np.ones_like(target), *(np.log(np.abs(x)) for _, x in inputs)])
    observed = np.log(np.abs(target))
    if not np.isfinite(matrix).all() or not np.isfinite(observed).all():
        return
    fitted = np.linalg.lstsq(matrix, observed, rcond=None)[0]
    powers = np.array([coefficient(value) for value in fitted[1:]])
    if np.any(np.abs(powers - fitted[1:]) > 2e-5) or np.any(np.abs(powers) > 6):
        return
    logarithm = matrix[:, 1:] @ powers
    magnitude = np.exp(logarithm)
    signed_factors = {index for index, order in enumerate(powers) if order == 1 and index >= len(variables)}
    odd_powers = {index for index, order in enumerate(powers) if order % 2 == 1}
    for signed_indices in (signed_factors, odd_powers):
        signs = np.ones_like(target)
        terms = []
        for index, ((name, values), order) in enumerate(zip(inputs, powers, strict=True)):
            if order == 0:
                continue
            signed = index in signed_indices
            signs *= np.sign(values) if signed else 1
            base = name if signed or np.all(values > 0) else f"abs({name})"
            terms.append(base if order == 1 else f"({base})**{float(order)!r}")
        sign_values = np.sign(target) * signs
        if np.all(sign_values == sign_values[0]):
            scale = sign_values[0] * np.exp(np.mean(observed - logarithm))
            submit(" * ".join([repr(float(scale)), *terms]), scale * signs * magnitude)


def monomials(y, columns, accept):
    cols = [(name, values) for name, values in columns if np.all(values != 0)]
    if not cols:
        return
    for element in [(), *[(item,) for item in log_factors(cols)]]:
        model_monomial(y, cols, element, lambda formula, prediction: accept(formula, prediction, "log_monomial"))
    if np.all(y >= 0) or np.all(y <= 0):
        sign = 1 if np.all(y >= 0) else -1
        for name, values in columns:
            model_monomial(np.hypot(y, values), cols, (), lambda formula, prediction:
                           accept(f"{sign} * sqrt(({formula})**2 - {name}**2)",
                                  sign * np.sqrt(prediction**2 - values**2), "monomial_square_difference"))
    if np.any(y == 0):
        return
    for name, scale in cols:
        if np.all(y / scale > 0):
            model_monomial((scale / y) ** 2 - 1, cols, (), lambda formula, prediction:
                           accept(f"{name} / sqrt(1 + {formula})", scale / np.sqrt(1 + prediction), "reciprocal_root"))
            model_monomial((y / scale) ** 2 - 1, cols, (), lambda formula, prediction:
                           accept(f"{name} * sqrt(1 + {formula})", scale * np.sqrt(1 + prediction), "monomial_scaled_root"))


def log_factors(cols):
    for name, values in cols:
        yield f"sin({name})", np.sin(values)
        yield f"sin(2 * {name})", np.sin(2 * values)
    for (a, x), (b, z) in combinations(cols, 2):
        ratio = x / z
        if np.all(ratio > 0):
            yield f"log({a} / {b})", np.log(ratio)
        yield f"sqrt({a}**2 + {b}**2)", np.hypot(x, z)
        yield f"({a} - {b})", x - z
        for c, w in cols:
            if c not in (a, b):
                difference = x - z
                phase = w * difference
                yield f"(({a} - {b}) / cos({c}))", difference / np.cos(w)
                yield f"(({a} - {b})**2 / (1 - cos({c} * ({a} - {b}))))", difference**2 / (1 - np.cos(phase))


def inverse_hyperbolic(y, columns, scales, bases, accept):
    raw_scales = [*scales, *((f"({a} * {b} / {c})", x * z / w) for
                   ((a, x), (b, z)), (c, w) in product(combinations_with_replacement(columns, 2), columns) if c not in (a, b))]
    trials = []
    for name, scale in raw_scales:
        if not np.isfinite(scale).all() or np.any(scale == 0):
            continue
        ratio = y / scale
        trials.append((name, scale, "inverse_tanh", np.tanh(ratio)))
        if np.all(ratio > 0) and np.min(ratio) > 0.05:
            trials.append((name, scale, "inverse_cosh", np.cosh(1 / ratio)))
        if np.all(ratio > 0) and np.max(ratio) < 50:
            trials.append((name, scale, "forward_cosh", np.cosh(ratio)))
    nonzero = [(name, scale, family, data) for name, scale, family, data in trials if np.linalg.norm(data) > 0]
    if not nonzero:
        return
    targets = np.stack([item[3] for item in nonzero])
    basis = np.stack([item[1] for item in bases])
    norm_targets = np.linalg.norm(targets, axis=1)
    norm_bases = np.linalg.norm(basis, axis=1)
    correlation = (targets / norm_targets[:, None]) @ (basis / norm_bases[:, None]).T
    for row, col in zip(*np.where(1 - correlation**2 < 1e-8)):
        name, scale, family, _ = nonzero[row]
        weight = coefficient(correlation[row, col] * norm_targets[row] / norm_bases[col])
        basis_name, values = bases[col]
        argument = f"({weight!r} * {basis_name})"
        values = weight * values
        if family == "inverse_tanh" and np.all(np.abs(values) < 1):
            accept(f"0.5 * {name} * log((1 + {argument}) / (1 - {argument}))", scale * np.arctanh(values), family)
        elif family == "inverse_cosh" and np.all(values > 1):
            accept(f"{name} / log({argument} + sqrt({argument}**2 - 1))", scale / np.arccosh(values), family)
        elif family == "forward_cosh" and np.all(values > 1):
            accept(f"{name} * log({argument} + sqrt({argument}**2 - 1))", scale * np.arccosh(values), family)


def quadratic_factors(columns):
    for name, values in columns:
        base = name if np.all(values >= 0) else f"abs({name})"
        root = np.sqrt(np.abs(values))
        for phase, angles in columns:
            if name != phase:
                yield f"(sqrt({base}) * cos({phase}))", root * np.cos(angles)
        for (left, a), (right, b) in combinations(columns, 2):
            if name not in (left, right):
                yield f"({name} * cos({left} - {right}))", values * np.cos(a - b)


def quadratic_balances(y, columns, vectors, accept):
    features = [(name, values) for name, values in vectors[1:] if np.isfinite(values).all() and 0 < np.std(values) < 1e100]
    if not features:
        return
    matrix = np.column_stack([values for _, values in features])
    factors = list(quadratic_factors(columns))
    all_rows = np.ones_like(y, dtype=bool)
    transforms = [(y, 1, 1)]
    if np.all(y >= 0) or np.all(y <= 0):
        transforms.append((np.sqrt(np.abs(y)), 2, 1 if np.all(y >= 0) else -1))
    for root, order, sign in transforms:
        target = root**2
        if not np.isfinite(target).all():
            continue
        for name, values in factors:
            masks = (all_rows, values >= 0, values < 0) if order == 2 and np.any(values < 0) and np.any(values > 0) else (all_rows,)
            for mask in masks:
                if np.count_nonzero(mask) < 32:
                    continue
                for weights, selected in quadratic_weights(target[mask], (root * values)[mask], matrix[mask]):
                    a = weights[0] + matrix[:, selected] @ weights[2:]
                    b = weights[1] * values
                    discriminant = b**2 + 4 * a
                    if not weights[1] or not np.isfinite(discriminant).all() or np.any(discriminant < 0):
                        continue
                    a_source = " + ".join(f"({float(value)!r} * {term})" for value, term in
                                          zip([weights[0], *weights[2:]], ("1", *(features[i][0] for i in selected)), strict=True)
                                          if value)
                    b_source = f"({float(weights[1])!r} * {name})"
                    for operator, branch_sign in (("+", 1), ("-", -1)):
                        predicted = (b + branch_sign * np.sqrt(discriminant)) / 2
                        formula = f"(({b_source} {operator} sqrt({b_source}**2 + 4 * ({a_source or '0'}))) / 2)"
                        accept(f"{sign} * {formula}**2" if order == 2 else formula, sign * predicted**order, "quadratic_balance")


def quadratic_weights(target, interaction, matrix):
    direction = interaction - interaction.mean()
    scale = np.linalg.norm(direction)
    if not np.isfinite(scale) or scale == 0:
        return
    direction /= scale
    centered = matrix - matrix.mean(axis=0)
    projected = centered - np.outer(direction, direction @ centered)
    norms = np.linalg.norm(projected, axis=0)
    normalized = projected / np.where(norms > 1e-12, norms, np.inf)
    remaining = target - target.mean()
    remaining -= direction * (direction @ remaining)
    selected = []
    for _ in range(min(3, matrix.shape[1])):
        scores = np.abs(normalized.T @ remaining)
        scores[selected] = -1
        selected.append(int(np.argmax(scores)))
        fit_matrix = np.column_stack((np.ones_like(target), interaction, matrix[:, selected]))
        fitted = np.linalg.lstsq(fit_matrix, target, rcond=None)[0]
        remaining = target - fit_matrix @ fitted
        yield np.array([coefficient(value) for value in fitted]), selected


def inverse_affine(y, columns, bases, accept):
    if np.any(y == 0):
        return
    finite = [(name, values) for name, values in bases if np.isfinite(values).all() and 1e-12 < np.std(values) < 1e100]
    if not finite:
        return
    raw = np.stack([values for _, values in finite])
    means = raw.mean(axis=1)
    centered = raw - means[:, None]
    norms = np.linalg.norm(centered, axis=1)
    normalized = centered / norms[:, None]
    scales = [("1", np.ones_like(y)), *columns, *((f"(1 / {name})", 1 / values) for name, values in columns if np.all(values != 0))]
    for scale_name, scale in scales:
        target = scale / y
        centered_target = target - target.mean()
        norm = np.linalg.norm(centered_target)
        if not np.isfinite(norm) or norm == 0:
            continue
        dot = normalized @ centered_target
        index = int(np.argmax(np.abs(dot)))
        if 1 - (dot[index] / norm) ** 2 > 1e-8:
            continue
        slope = coefficient(dot[index] / norms[index])
        intercept = coefficient(target.mean() - slope * means[index])
        accept(f"{scale_name} / ({intercept!r} + {slope!r} * {finite[index][0]})", scale / (intercept + slope * raw[index]),
               "inverse_affine")
