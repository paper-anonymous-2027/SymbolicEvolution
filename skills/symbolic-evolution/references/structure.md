# Structural & Dynamics Diagnostics

Denote the target by `y` and always submit expressions using exact column names from `task.json`. Combine only small sets of terms supported by units, variable descriptions, or data evidence. Use deterministic subsamples for rapid structural screening, then rely on native tools for training-set parameter fitting and full validation scoring. Have `code_executor` report valid sample counts, fitted coefficients, relative residuals, and grouped residuals (logging group sizes when any group is empty). Always check domains before applying logs, divisions, or inverse functions, and inspect tail samples separately for heavy-tailed distributions.

## Structural Diagnostic Table

| Observed Pattern | Recommended Diagnostic Computation | Pre-Submission Verification |
|---|---|---|
| Target magnitude scales proportionally with several variables | Factor out a supported product, ratio, or power as scale `s`, and inspect `y / s` against remaining variables. When two fitted exponents are close, compare `sqrt(u*v)`, `sqrt(u**2 + v**2)`, and supported linear sums side by side. | Compare residuals near the diagonal vs. off-diagonal regions where variables diverge; substitute supported scale back to `y`. |
| Target behaves like a component alongside inputs, or residual varies with symmetric magnitudes | Test whether `scale**2 - y**2` is explained by a few squared inputs. Compare unit-coefficient square sums, training-fitted square sums, and linear differences with grouped residuals. | Verify non-negativity inside `sqrt(...)` and target sign branch; immediately submit the original-scale radical expression if supported. |
| Positive target resembles a square root, or squaring smooths the relation | Square `y / scale` and test linear combinations of supported terms; compare residual distributions before and after squaring. | Check radicand sign across the domain and restore the observed sign branch before scoring. |
| Target exhibits poles, sign flips, or reciprocal-product behavior | Factor out scale `s` and compare `y / s` vs. `s / y` side by side. Test low-degree product terms and signed sums, or cross-multiply `y * denominator ≈ numerator`. | Fit away from poles, then validate sign on both sides of each pole, near-zero denominators, and full-sample error. |
| Normalized target `g = y / s` approaches a non-zero constant as dimensionless `u -> 0` | Check whether `u / g` varies with `log1p(k * u)`, `u`, or low-degree algebraic terms; compare parsimonious full functional forms first. | Verify log domain and small-`u` limit; check large-`u` regime on the original target. Use `np.log1p` in diagnostics and `log(1 + ...)` in native submissions. |
| Clues of exponential, logarithmic, or inverse-function structure | Normalize by a supported scale first, then test whether an invertible transform exposes a simple relation. Compare even functions/inverses under even symmetry, and low-order trigonometric terms under periodicity. | Verify inverse branch and domain, map back to original `y`, and submit. |

## Parsimony, Fixed Constants, and Iterative Refinement

Register both evidence-backed fixed compact forms and free-parameter fitted versions. For example, when a fitted coefficient is near `0`, `1`, or `2`, compare full validation error and grouped residuals with the constant fixed. Once a compact form approaches observation precision, test whether high-magnitude samples or input strata reproduce a systematic residual direction before adding extra constants or terms.

When broad symbolic search returns only bloated expressions, extract the unexplained low-dimensional relation from the best short expression and its residual, re-search on the relevant subset of features or transformed target, and evaluate the reconstructed law back on the original target.

## Anonymous Variables (`Transform-Anon`)

When semantic names and units are masked, infer scale and strata directly from sample distributions:
- If `y` has an upper envelope `s`, compare `s - y`, `s**2 - y**2`, and `1 - (y / s)**2` against small square sums, products, and ratios.
- If the sign flips across a pole, inspect `s / y - 1` against compact variable combinations and simple trigonometric terms, then immediately substitute back to `y`.
- Once a compact factor explains magnitude, test multiplicative separation in log coordinates or multiply the scale back into `y` and test small signed sums.
- Near saturation of `y` or its reciprocal, test whether low-dimensional coordinates explain `tanh(y / s)` or `cosh(s / y)`, then reconstruct via natively supported `log` and `sqrt` while checking domains.
- If normalized `y` monotonically approaches a pole, compare reciprocals against raw variables and their squares (favoring squares when symmetry is observed).

## Dynamics Variables (ODEs & Rate Laws)

When the target is a rate of change, time derivative, or acceleration, use variable descriptions to distinguish time from state variables. Along a single training trajectory, time and state can be strongly collinear:
- Always evaluate at least one state-dependent compact formula and inspect grouped residuals on the original target after adding state terms.
- Consider state powers, trigonometric state terms, signed velocity/damping terms, state-state products, and state-time interactions (including exponential time modulation).
- Fit on training data and verify on validation before exploring higher-complexity trajectory fits. Register valid compact state laws early.
