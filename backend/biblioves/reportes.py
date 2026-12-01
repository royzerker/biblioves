"""Indicadores de gestión con enfoque funcional.

Todas son funciones puras: reciben la lista de préstamos y devuelven un resultado
nuevo sin modificarla. Se usan map, filter, reduce y funciones lambda.
"""

from __future__ import annotations

from collections import Counter
from datetime import date
from functools import reduce


def libros_mas_prestados(prestamos, top: int = 5) -> list[tuple[str, int]]:
    """Títulos con más préstamos: [(titulo, veces), ...]."""
    titulos = map(lambda p: p.libro.titulo, prestamos)
    return Counter(titulos).most_common(top)


def porcentaje_devolucion_a_tiempo(prestamos) -> float:
    """% de préstamos devueltos dentro del plazo (sobre los ya devueltos)."""
    devueltos = list(filter(lambda p: p.fecha_devolucion is not None, prestamos))
    if not devueltos:
        return 0.0
    a_tiempo = reduce(lambda acc, p: acc + (1 if p.devuelto_a_tiempo() else 0), devueltos, 0)
    return round(a_tiempo * 100 / len(devueltos), 1)


def prestamos_por_genero(prestamos) -> dict[str, int]:
    """Cantidad de préstamos por género literario."""
    return dict(Counter(map(lambda p: p.libro.genero or "Sin género", prestamos)))


def prestamos_por_tipo_lector(prestamos) -> dict[str, int]:
    """Préstamos de adultos vs. menores."""
    return dict(Counter(map(lambda p: p.lector.TIPO, prestamos)))


def promedio_dias_retraso(prestamos, hoy: date | None = None) -> float:
    """Días de retraso promedio entre los préstamos que se pasaron del plazo."""
    retrasos = list(filter(lambda d: d > 0, map(lambda p: p.dias_retraso(hoy), prestamos)))
    if not retrasos:
        return 0.0
    return round(reduce(lambda a, b: a + b, retrasos) / len(retrasos), 1)


def resumen(prestamos, hoy: date | None = None) -> dict[str, float | int]:
    """Tarjetas del panel: totales en una sola pasada declarativa."""
    return {
        "total": len(prestamos),
        "activos": len(list(filter(lambda p: p.esta_activo(), prestamos))),
        "vencidos": len(list(filter(lambda p: p.esta_vencido(hoy), prestamos))),
        "a_tiempo": porcentaje_devolucion_a_tiempo(prestamos),
        "retraso_promedio": promedio_dias_retraso(prestamos, hoy),
    }
