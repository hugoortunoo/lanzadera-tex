// Sample Typst engineering chapter for lz-typ2tex validation

= Hidráulica de canales abiertos

#diap[Referencia: Régimen permanente gradualmente variado · Unidades SI]

#esencial[
  La energía específica $E = y + frac(v^2, 2 g)$ alcanza su valor mínimo en el *calado crítico* $y_c$, donde el número de Froude verifica $Fr = 1$.
]

== Ecuación de energía específica

En una sección rectangular de caudal unitario $q = Q / b$, la energía específica viene dada por:

$ E(y) = y + (q^2)/(2 g y^2) $

Cuando $Fr < 1$ el régimen es *subcrítico* (control aguas abajo); cuando $Fr > 1$ el régimen es *supercrítico* (control aguas arriba).

- En sección rectangular: $y_c = (q^2 / g)^(1/3)$ y $E_(min) = 3/2 y_c$.
- Las pérdidas por fricción siguen la fórmula de Manning: $S_f = (n^2 v^2)/(R_h^(4/3))$.
  - Para hormigón liso suele adoptarse $n approx 0","013\text{--}0","015$.

#tabla(
  [Clasificación del régimen hidráulico según el número de Froude],
  (1.2fr, 1fr, 2.2fr),
  [Régimen], [Criterio], [Control hidráulico],
  [Subcrítico], [$Fr < 1$], [Perturbaciones se propagan aguas arriba; control aguas abajo],
  [Crítico], [$Fr = 1$], [Energía específica mínima $E_(min)$],
  [Supercrítico], [$Fr > 1$], [Perturbaciones solo avanzan aguas abajo; control aguas arriba],
)

#errores[
  No mezclar unidades de $q$ ($\text{m}^2/\text{s}$) con el caudal total $Q$ ($\text{m}^3/\text{s}$) al evaluar $y_c$.
]
