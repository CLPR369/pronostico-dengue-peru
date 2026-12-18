"""Colores del panel: fondo morado oscuro; cian y ámbar distinguen modelo y persistencia con daltonismo."""
FONDO, PANEL_BG, TEXTO, TENUE = "#0F0B24", "#1B1540", "#ECE9FF", "#B4ADD6"
CIAN, AMBAR, MAGENTA, VIOLETA = "#22D3EE", "#FBBF24", "#E040FB", "#8B5CF6"
REJILLA = "rgba(236,233,255,0.08)"
# Pares (texto, fondo) que muestra el panel; una prueba exige contraste WCAG de al menos 4,5.
PARES_TEXTO = [(TEXTO, FONDO), (TENUE, FONDO), (TEXTO, PANEL_BG), (TENUE, PANEL_BG), (CIAN, FONDO),
               (AMBAR, FONDO), (CIAN, PANEL_BG), (AMBAR, PANEL_BG), (MAGENTA, PANEL_BG)]


def contraste(a: str, b: str) -> float:
    """Razón de contraste WCAG 2 entre dos colores #RRGGBB."""
    def lum(color: str) -> float:
        c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    l1, l2 = sorted((lum(a), lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)
