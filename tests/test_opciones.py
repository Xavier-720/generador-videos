"""Pruebas de las opciones y de la preparación de fotos (no necesitan FFmpeg)."""
import argparse
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import generar_video as gv


class Opciones(unittest.TestCase):
    def test_tamano_valido(self):
        self.assertEqual(gv.leer_tamano("1080x1920"), (1080, 1920))

    def test_tamano_invalido(self):
        for texto in ("1080", "axb", "1081x1920", "0x100", "-2x100"):
            with self.subTest(texto), self.assertRaises(argparse.ArgumentTypeError):
                gv.leer_tamano(texto)

    def test_segundos_mayores_que_la_transicion(self):
        self.assertEqual(gv.leer_segundos("2.5"), 2.5)
        for texto in ("1", "0", "nada"):
            with self.subTest(texto), self.assertRaises(argparse.ArgumentTypeError):
                gv.leer_segundos(texto)

    def test_vueltas_positivas(self):
        self.assertEqual(gv.leer_opciones(["--vueltas", "2"]).vueltas, 2)
        with self.assertRaises(argparse.ArgumentTypeError):
            gv.leer_positivo("0")


class Fotos(unittest.TestCase):
    def test_vertical_y_horizontal_llenan_el_cuadro(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i, tam in enumerate([(300, 600), (600, 300)]):
                origen, destino = Path(tmp) / f"o{i}.png", Path(tmp) / f"d{i}.jpg"
                Image.new("RGB", tam, (200, 80, 40)).save(origen)
                gv.preparar_foto(origen, destino)
                with Image.open(destino) as img:
                    self.assertEqual(img.size, (gv.ANCHO * 2, gv.ALTO * 2))


if __name__ == "__main__":
    unittest.main()
