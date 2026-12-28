---
title: Cracked Membrane Panel Mechanics
subtitle: Reference calculation note compiled with lanzadera-tex v1.2.0
tema: hormigon
idioma: en
si: true
bibliography: references.bib
bib_style: unsrt
discipline: Structural Concrete & Mechanics
author: lanzadera-tex Showcase
reference: Eurocode 2 / MCFT Verification Note
---

# Equilibrium of Cracked Concrete Struts

> [!IMPORTANT] Governing Design Principle
> For a cracked reinforced concrete membrane element with principal tensile stress $\sigma_{c1d} = 0$, reinforcement design depends directly on the chosen strut inclination $\theta$ and the concrete softening factor $\nu$ [@vecchio1986; @en1992].

The principal compressive stress in the concrete strut satisfies:

$$
-\sigma_{c2d} = |\tau_{xyd}|(\tan\theta + \cot\theta) = \frac{2|\tau_{xyd}|}{\sin(2\theta)} \ge 2|\tau_{xyd}|
$$

The minimum compression occurs at $\theta = 45^\circ$, where $-\sigma_{c2d} = 2|\tau_{xyd}| \le \nu f_{cd}$. For a reference concrete grade $f_{ck} = \lzsi{30}{\mega\pascal}$ and steel $f_{yk} = \lzsi{500}{\mega\pascal}$, see [lanzadera-tex on GitHub](https://github.com/hugoortunoo/lanzadera-tex).

## Design Parameters Summary

| Parameter | Symbol | Typical Range (SI) | Verification Note |
|---|---|---|---|
| Concrete softening factor | ν | 0.40 – 0.60 | MCFT [@vecchio1986]: $\nu = (1 + 110\varepsilon_{c1d})^{-1}$ |
| Strut inclination | θ | 21.8° – 45° | Eurocode 2 [@en1992] optimum at $\theta = 45^\circ$ |
| Design shear stress | τ_xyd | ≤ 0.25 f_cd | Check crushing before yielding |

> [!WARNING] Crushing Limit Check
> Never adopt $\nu = 0.60$ blindly under large transverse tensile strains $\varepsilon_{c1d}$; verify with the MCFT softening curve first.

### Verification Checklist

1. Verify equilibrium in both orthogonal directions:
   - Longitudinal steel ratio `rho_x`
   - Transverse steel ratio `rho_y`
2. Check strut crushing $-\sigma_{c2d} \le \nu f_{cd}$ with $\varepsilon_{c1d} \ge 0$.
3. Confirm anchorage detailing across the crack band.

#### Reference Python Snippet

```python
import math

def strut_compression_factor(theta_deg: float) -> float:
    rad = math.radians(theta_deg)
    return math.tan(rad) + 1.0 / math.tan(rad)
```
