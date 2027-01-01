"""enmascarar_cedulas: tapa cédulas dictadas en el pleno, también mal transcritas.

Run: python -m unittest discover tests
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "utils"))
import enmascarar_cedulas as ec  # noqa: E402


def cedula(base: str) -> str:
    """Completa 9 dígitos inventados con su verificador, sin escribir una cédula aquí."""
    return next(base + str(d) for d in range(10) if ec.cedula_valida(base + str(d)))


CED = cedula("170000000")
TAPADA = CED[:2] + "******" + CED[-2:]


class EnmascararTest(unittest.TestCase):
    def test_cedula_valida_sin_la_palabra(self):
        self.assertEqual(ec.enmascarar(f"portador de {CED}, como"), f"portador de {TAPADA}, como")

    def test_mal_transcritas_tras_la_palabra(self):
        self.assertEqual(ec.enmascarar("con cédula 20.000000, de"), "con cédula 20.****00, de")
        self.assertEqual(ec.enmascarar("cédula 20 000 00000, X"), "cédula 20 *** ***00, X")
        self.assertEqual(ec.enmascarar("cédula 09000-00000, X"), "cédula 09***-***00, X")
        self.assertEqual(ec.enmascarar("Cédula 090000000. X"), "Cédula 09*****00. X")
        self.assertEqual(ec.enmascarar("cédula 09-00-00 y 0-0-00 de"), "cédula 09-**-** y *-*-00 de")

    def test_no_toca_otros_numeros(self):
        for t in ("oficio CNE-SG-2025-000264-OF", "Votos 3.948.532", "período 2025-2029",
                  "cédula catastral del predio número 12345678", "cédula de la ciudadana, 14 de mayo de 2025"):
            self.assertEqual(ec.enmascarar(t), t)

    def test_numero_en_el_segmento_siguiente(self):
        s = {"text": "con cédula número 20.000000 y", "segments": [
            {"text": "con cédula número"}, {"text": "20.000000 y"}]}
        self.assertTrue(ec.enmascarar_sesion(s))
        self.assertEqual([x["text"] for x in s["segments"]], ["con cédula número", "20.****00 y"])
        self.assertFalse(ec.enmascarar_sesion(s))


if __name__ == "__main__":
    unittest.main()
