# Snippets compilables

Cada archivo `.tex` de este directorio es un documento mínimo y autónomo que
debe compilar. Son la base de la regla «compila o no existe»:

- `pytest -m compile` los compila si hay un motor TeX instalado.
- GitHub Actions los compila con TeX Live en cada push.
- Si añades un ejemplo de código a una referencia, añade aquí su snippet.

## Compilar en local con varios motores

El test usa el primer motor del `PATH` (`pdflatex`, `lualatex`, `xelatex`,
`tectonic`) o el que pida `LATEX_ENGINE`:

```bash
# un motor concreto, sin instalarlo en el PATH global del sistema
PATH=/ruta/al/binario:$PATH pytest -m compile
LATEX_ENGINE=tectonic PATH=/ruta/a/tectonic:$PATH pytest -m compile
LATEX_ENGINE=lualatex PATH=/ruta/a/texlive/bin/x86_64-linux:$PATH pytest -m compile
```

No hace falta un TeX Live completo: Tectonic descarga sus paquetes bajo demanda
en una caché local, y una distribución mínima necesita al menos `amsmath`,
`booktabs` y las clases base. El test comprueba que cada snippet genera su PDF;
guarda los PDF y la salida de cada motor como evidencia al probar una release.

## Inventario

| Snippet | Dominio |
|---|---|
| `01-minimal.tex` | estructura mínima de documento |
| `02-math.tex` | matemáticas con amsmath |
| `03-table.tex` | tablas con booktabs |
| `04-beamer.tex` | presentaciones con beamer |
| `05-thesis.tex` | tesis con book y preliminares |
| `06-paper.tex` | paper con abstract y bibliografía |
