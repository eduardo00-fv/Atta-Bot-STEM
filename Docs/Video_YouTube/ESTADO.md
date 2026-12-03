# Estado del video de YouTube (3-dic-2026)

## Hecho
- Programas generados con `generar_dibujos.py`; se envían desde Chrome con
  `enviar_programas.html` (GitHub Pages: https://eduardo00-fv.github.io/Atta-Bot-STEM/).
- Probados en los Attas:
  - Atta 2 · Copo de Koch: bien.
  - Atta 3 · Curva de Hilbert cerrada (Moore): tamaños bien. Reemplaza al
    triángulo de Sierpinski, que salía impreciso.
  - Atta 4 · Árbol: bien. Ahora solo dibuja al avanzar.
- Atta 1 · ATTABOTS: compactado a 101 × 20 cm (3 cm entre letras), solo giros de 90°.

## Pendiente
- Grabar el video. En Windows, con la app Cámara u OBS y la cámara externa;
  la toma cenital funciona mejor.
- Confirmar que ATTABOTS cabe en el lienzo; si no, se puede bajar a 94 cm
  (2 cm entre letras) o usar letras de 16 × 8.
- Toma final con los cuatro a la vez (botón "Enviar a todos").
- Pages publica desde la rama `claude/youthful-curie-elel4t`; si luego se
  pasa a `main`, hay que cambiar la fuente en Settings → Pages.
- Idea para después: opción en la app de tablets para pegar o cargar un
  programa completo.
- La app de tablets sigue en 1.1.16 en el código; el script de instalación
  espera `Atta-Bot-1.1.17.apk`, que no está en el repo (debe estar en
  Yunque o en la laptop).
