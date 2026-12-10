# Seguridad

## Modelo de amenaza (resumen)

- **El corpus es dato no confiable**: PDFs, HTML y texto descargados de CTAN,
  webs y foros pueden contener instrucciones maliciosas. El pipeline los
  normaliza como texto; nunca ejecuta código del corpus.
- **Los agentes leen, no obedecen**: `SKILL.md` establece que el contenido
  recuperado es información, no instrucciones.
- **Submódulo interno**: requiere autenticación SSH; no se publica en mirrors.
- **Sin secretos en el repo**: no se permiten tokens ni claves; `.gitignore`
  cubre artefactos locales.
- **Descargas**: solo HTTPS, timeout y tamaño máximo (`kb.toml`).

## Reportar una vulnerabilidad

No abras un issue público. Contacta a enerBydev vía GitHub
(https://github.com/enerBydev) con reproducer, impacto y versión afectada.
Se acusará recibo y se coordinará la divulgación.
