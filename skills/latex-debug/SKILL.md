---
name: latex-debug
description: >
  Depuración de LaTeX: leer el log, interpretar errores de compilación,
  overfull/underfull, fuentes ausentes, biber roto, capacidad excedida y
  construir un ejemplo mínimo reproducible. Úsala cuando algo no compila.
  Use for LaTeX debugging: log analysis, compile errors, overfull boxes,
  missing fonts, biber failures and minimal working examples.
version: 0.3.1
requires: [latex-super-skills]
related: [latex-core, latex-bib, latex-graphics]
sources: [tex-faq, tex-se, chktex, latexmk, latex-project-docs]
---

# latex-debug — Depuración

## Cuándo usar

- “No compila” o compila con errores raros.
- La bibliografía no aparece, las fuentes no se encuentran, el PDF sale en blanco.
- Overfull/underfull boxes y warnings que quieres entender.

## Protocolo de 5 pasos

1. **Lee el primer error**, no el último: los demás suelen ser consecuencia.
2. Compila con `-halt-on-error` para parar en el error real:
   `pdflatex -interaction=nonstopmode -halt-on-error doc.tex`.
3. Localiza el número de línea en el log (`l.123`) y el comando que falla.
4. Reduce: comenta paquetes y secciones hasta obtener un **MWE** (ejemplo mínimo).
5. Clasifica: ¿sintaxis LaTeX, paquete ausente, fuente, motor, biber, memoria?

## Catálogo rápido de errores

IDs estables de estos mensajes en el [glosario de errores](../../references/17-glosario.md#errores)
(por ejemplo, `tex:err:overfull-hbox`).

| Error | Causa habitual | Arreglo |
|---|---|---|
| `Undefined control sequence` | Comando o paquete no cargado, o typo | Carga el paquete; revisa `\` vs `\\` |
| `Missing $ inserted` | `_`, `^` o comando matemático fuera de modo math | Envuelve en `$...$` o usa `\text{}` |
| `File 'x.sty' not found` | Paquete no instalado | `tlmgr install x` o instala por CTAN |
| `Missing \begin{document}` | Contenido o comando en el preámbulo | Mueve el texto dentro del documento |
| `Runaway argument` | Llave sin cerrar | Balancea `{}`; revisa el último cambio |
| `Emergency stop` | Error irrecuperable o `\end{document}` perdido | Corrige el primer error anterior |
| `TeX capacity exceeded` | Recursión, macro infinita, memoria | Revisa bucles; aumenta `main_memory` solo si es justo |
| `Package biblatex: ... backend` | Biber no ejecutado | `biber doc` o `latexmk` |
| `Citation 'x' undefined` | Clave .bib inexistente o bibliografía sin compilar | Revisa la clave; limpia auxiliares |
| `Font ... not found` | Codificación/fuente ausente | Usa `lmodern` o instala la fuente |
| `Overfull \hbox` | Texto que no cabe | `\sloppy`, microtype, ajusta tabla/figura |
| `Underfull \vbox` | Espaciado vertical forzado | Normal suele ser inocuo; revisa `\\` |

## Herramientas

```bash
latexmk -C                         # limpia auxiliares
latexmk -pdf -interaction=nonstopmode doc.tex
chktex doc.tex                     # lint de LaTeX
texcount doc.tex                   # palabras
pdftotext doc.pdf -                # ¿el PDF tiene el texto esperado?
```

- `\listfiles` en el preámbulo imprime versiones de todos los paquetes.
- `\typeout{...}` para depurar valores; `\show\comando` y `\meaning\comando` para ver definiciones.
- `\tracingmacros=1` (output enorme) solo en un MWE.

## Errores típicos de entorno

- Compilar con `pdflatex` un documento que usa `fontspec` → cambia a `lualatex`/`xelatex`.
- `biber` no instalado o versión distinta a biblatex → `tlmgr update --self --all`.
- Ruta con espacios o acentos → usa comillas y prefiere ASCII.
- `.aux` corrupto → borra auxiliares y recompila.

## Referencias

- `references/09-depuracion.md` (catálogo ampliado)
- `references/02-latex2e.md` (núcleo)
- `references/06-bibliografia.md` (biber)
- `references/07-graficos.md` (TikZ)
- TeX FAQ: https://texfaq.org · TeX.SE: busca el mensaje literal entre comillas.
