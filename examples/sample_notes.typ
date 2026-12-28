// Sample Typst engineering chapter for lz-typ2tex v1.2.0 validation

= Hidráulica de canales abiertos

#diap[Referencia: Régimen permanente gradualmente variado · Unidades SI]

#esencial[
  La energía específica $E = y + frac(v^2, 2 g)$ alcanza su valor mínimo en el *calado crítico* $y_c$, donde el número de Froude verifica $Fr = 1$ (@chow1959). Consulta la documentación en #link("https://github.com/hugoortunoo/lanzadera-tex")[lanzadera-tex].
]

== Ecuación de energía específica y formulación matricial

En una sección rectangular de caudal unitario $q = Q / b$, la energía específica viene dada por:

$ E(y) = y + (q^2)/(2 g y^2) $

El sistema hiperbólico de Saint-Venant en forma cuasilineal se escribe mediante la matriz jacobiana:

$ partial_t vec(y, q) + mat(0, 1; g y - v^2, 2 v) partial_x vec(y, q) = vec(0, g y (S_0 - S_f)) $

El tipo de régimen queda definido por tramos según el número de Froude:

$ "Régimen"(Fr) = cases("subcrítico" & "si " Fr < 1, "crítico" & "si " Fr = 1, "supercrítico" & "si " Fr > 1) $

- En sección rectangular: $y_c = (q^2 / g)^(1/3)$ y $E_(min) = 3/2 y_c$.
- Las pérdidas por fricción siguen la fórmula de Manning (@chow1959): $S_f = (n^2 v^2)/(R_h^(4/3))$.
  - Para hormigón liso suele adoptarse $n approx 0","013\text{--}0","015$.

#tabla(
  [Clasificación del régimen hidráulico según el número de Froude],
  (1.2fr, 1fr, 2.2fr),
  [Régimen], [Criterio], [Control hidráulico],
  [Subcrítico], [$Fr < 1$], [Perturbaciones se propagan aguas arriba; control aguas abajo],
  [Crítico], [$Fr = 1$], [Energía específica mínima $E_(min)$],
  [Supercrítico], [$Fr > 1$], [Perturbaciones solo avanzan aguas abajo; control aguas arriba],
)

```python
g = 9.81
yc = (q**2 / g) ** (1.0 / 3.0)
```

#errores[
  No mezclar unidades de $q$ ($\text{m}^2/\text{s}$) con el caudal total $Q$ ($\text{m}^3/\text{s}$) al evaluar $y_c$.
]
