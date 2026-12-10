# Snippets compilables

Cada archivo `.tex` de este directorio es un documento mínimo y autónomo que
debe compilar. Son la base de la regla «compila o no existe»:

- `pytest -m compile` los compila si hay un motor TeX instalado.
- GitHub Actions los compila con TeX Live en cada push.
- Si añades un ejemplo de código a una referencia, añade aquí su snippet.
