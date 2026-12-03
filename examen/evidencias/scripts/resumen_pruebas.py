import xml.etree.ElementTree as ET
import json

total = 0

print("=== RESULTADOS DE PRUEBAS AUTOMATIZADAS ===\n")

for archivo, nombre in [
    ("unitarias.xml", "Pruebas unitarias y de contrato"),
    ("e2e.xml", "Pruebas E2E")
]:
    casos = list(
        ET.parse("resultados/" + archivo).iter("testcase")
    )

    aprobadas = sum(
        all(c.find(t) is None for t in (
            "failure", "error", "skipped"
        ))
        for c in casos
    )

    print(f"{nombre}: {aprobadas}/{len(casos)} aprobadas")
    total += aprobadas

print(f"\nTotal de pruebas aprobadas: {total}")

print("\n=== VERIFICACION DE REQUISITOS ===\n")

with open("resultados/verificacion.json") as f:
    requisitos = json.load(f)

for requisito in requisitos:
    print(f'{requisito["id"]}: {requisito["resultado"].upper()}')
