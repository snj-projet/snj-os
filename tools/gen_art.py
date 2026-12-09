#!/usr/bin/env python3
"""Génère les visuels de SNJ OS en style dot-matrix (SVG).

Usage : python3 tools/gen_art.py <dossier_de_sortie>
Produit :
  wallpaper.svg  3840x2160  fond d'écran (et fond du GRUB installé)
  logo.svg       64x64      icône du menu et de SNJ Setup
  splash.svg     640x480    menu de démarrage de l'ISO (rendu en 640x480 et 800x600 par live-build)
  bootlogo.svg   560x112    logo de l'animation de chargement (fond transparent)
  dot.svg        48x48      point rouge qui pulse pendant le chargement
"""
import pathlib
import sys

RED = "#D71921"
WHITE = "#F2F2F2"
GRID = "#161616"

# Glyphes 5x7 : '#' = point allumé
GLYPHS = {
    "S": [".###.", "#...#", "#....", ".###.", "....#", "#...#", ".###."],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}
TITLE = "SNJ OS"


def text_width(text, pitch):
    return (len(text) * 6 - 1) * pitch


def dots_for_text(text, x0, y0, pitch, radius, color):
    out = []
    for i, ch in enumerate(text):
        for row, line in enumerate(GLYPHS[ch]):
            for col, cell in enumerate(line):
                if cell == "#":
                    cx = x0 + (i * 6 + col) * pitch + pitch / 2
                    cy = y0 + row * pitch + pitch / 2
                    out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius}" fill="{color}"/>')
    return out


def svg_open(w, h):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'


def dark_background(w, h, grid_step):
    dot_r = grid_step * 0.046
    return [
        f'<defs><pattern id="g" width="{grid_step}" height="{grid_step}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{grid_step / 2}" cy="{grid_step / 2}" r="{dot_r:.2f}" fill="{GRID}"/></pattern></defs>',
        f'<rect width="{w}" height="{h}" fill="#000"/>',
        f'<rect width="{w}" height="{h}" fill="url(#g)"/>',
    ]


def titled_screen(w, h, pitch, center_y, grid_step):
    """Fond noir à grille de points, « SNJ OS » en points blancs et le point rouge."""
    tw = text_width(TITLE, pitch)
    x0 = (w - tw) / 2
    y0 = center_y - 3.5 * pitch
    parts = [svg_open(w, h), *dark_background(w, h, grid_step)]
    parts += dots_for_text(TITLE, x0, y0, pitch, pitch * 0.375, WHITE)
    parts.append(f'<circle cx="{x0 + tw + pitch * 1.5:.1f}" cy="{y0 + 6.5 * pitch:.1f}" r="{pitch * 0.55:.1f}" fill="{RED}"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def wallpaper():
    return titled_screen(3840, 2160, pitch=40, center_y=1080, grid_step=48)


def splash():
    # Le menu de démarrage occupe la moitié basse : le titre va dans le tiers haut.
    return titled_screen(640, 480, pitch=9, center_y=130, grid_step=12)


def bootlogo():
    pitch = 16
    w, h = text_width(TITLE, pitch), 7 * pitch
    parts = [svg_open(w, h), *dots_for_text(TITLE, 0, 0, pitch, 6, WHITE), "</svg>"]
    return "\n".join(parts)


def dot():
    return "\n".join([svg_open(48, 48), f'<circle cx="24" cy="24" r="20" fill="{RED}"/>', "</svg>"])


def logo():
    parts = [svg_open(64, 64)]
    parts += dots_for_text("S", 10, 4, 8, 3.2, WHITE)
    parts.append(f'<circle cx="54" cy="54" r="5" fill="{RED}"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, render in [("wallpaper", wallpaper), ("logo", logo), ("splash", splash),
                         ("bootlogo", bootlogo), ("dot", dot)]:
        (out / f"{name}.svg").write_text(render(), encoding="utf-8")
    print(f"Visuels générés dans {out}")


if __name__ == "__main__":
    main()
