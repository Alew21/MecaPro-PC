# MecaPro 2.0 para Windows

App de escritorio (PySide6) de ingeniería mecánica y mantenimiento: equipos, plan de mantenimiento con alertas,
órdenes de trabajo, RCA, AMEF, 23 calculadoras, materiales, biblioteca y asistente IA (Gemini gratis o Claude).

- Clave inicial: **MecaPro2026** (cámbiala en Ajustes → Seguridad).
- Datos: `%APPDATA%\MecaPro\mecapro.json` (con respaldo automático).
- Probar sin compilar: `pip install -r requirements.txt` y luego `python MecaPro.py`.
- Compilar: GitHub Actions (`.github/workflows/compilar-exe.yml`) genera `MecaPro.exe`.

## Novedades 2.0
- Biblioteca técnica: 550 rodamientos ISO dibujados y animados, generador de engranes con evolvente real, cadenas, bandas, chumaceras y sufijos.
- Normas ISO: 189 normas resumidas y herramientas (roscas, ISO 2768, balanceo, viscosidad, rugosidad, IP, limpieza, corrosividad).
- Taller inteligente: alineación de ejes, pronóstico de vida, simulador de fallas, estetoscopio con micrófono, rondas con etiquetas QR, fugas de aire, repuestos, LOTO, reparar o reemplazar y registro por voz (Windows + H).
- Elegir rodamientos de la biblioteca desde las calculadoras y en cada equipo.

## Licencia
Código abierto bajo licencia MIT (ver `LICENSE`).

## Code signing policy
Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org).

- Committers and reviewers: [miembros del repositorio](../../graphs/contributors)
- Approvers: el propietario del repositorio

Solo se firman versiones compiladas por GitHub Actions desde este repositorio y publicadas en *Releases*.

## Privacy policy
This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.

En concreto: MecaPro guarda todo en tu PC (`%APPDATA%\MecaPro`). Solo se conecta a internet si **tú** escribes una clave de IA en Ajustes y usas el Asistente IA; en ese caso tu pregunta (y la imagen, si adjuntas una) se envía a Google Gemini o a Anthropic Claude, según el proveedor que elijas. Sin clave, el asistente queda desactivado. La opción "Iniciar MecaPro con Windows" viene apagada y solo se activa si la marcas.
