# Cracked Membrane Panel Mechanics

> This sample illustrates deterministic Markdown-to-LaTeX conversion with Unicode Greek symbols (σ, ε, θ, ν), inline/display equations, and black-bordered engineering tables.

## Equilibrium of Cracked Concrete Struts

For a cracked reinforced concrete membrane element with principal tensile stress $\sigma_{c1d} = 0$, the concrete compressive strut stress satisfies:

$$
-\sigma_{c2d} = |\tau_{xyd}|(\tan\theta + \cot\theta) = \frac{2|\tau_{xyd}|}{\sin(2\theta)} \ge 2|\tau_{xyd}|
$$

The minimum compression occurs at $\theta = 45^\circ$, where $-\sigma_{c2d} = 2|\tau_{xyd}| \le \nu f_{cd}$.

### Design Parameters Summary

| Parameter | Symbol | Typical Range (SI) | Verification Note |
|---|---|---|---|
| Concrete softening factor | ν | 0.40 – 0.60 | MCFT: $\nu = (1 + 110\varepsilon_{c1d})^{-1}$ |
| Strut inclination | θ | 21.8° – 45° | Optimum reinforcement at $\theta = 45^\circ$ |
| Design shear stress | τ_xyd | ≤ 0.25 f_cd | Check crushing before yielding |

### Verification Checklist

1. Verify equilibrium in both reinforcement directions (`rho_x`, `rho_y`).
2. Check strut crushing $-\sigma_{c2d} \le \nu f_{cd}$ with $\varepsilon_{c1d} \ge 0$.
3. Confirm detailing anchorage length across cracks.
