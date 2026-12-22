# Bot de Telegram para analizar capturas de Aviator

Este proyecto es un punto de partida: recibe capturas, intenta leer multiplicadores
con OCR, te muestra los valores detectados y solo los guarda cuando escribes
`/confirm`. Después calcula estadísticas descriptivas del historial.

**No predice resultados futuros.** Los resultados pasados no permiten conocer
con certeza ni calcular de forma fiable el siguiente multiplicador.

## 1. Crear el bot en Telegram
1. Abre Telegram y busca `@BotFather`.
2. Envía `/newbot` y sigue las instrucciones.
3. Copia el token que te entrega. No lo compartas con nadie.

## 2. Preparar el equipo
Necesitas Python 3.10 o superior y Tesseract OCR instalado.

- Windows: instala Tesseract OCR y agrega su carpeta de instalación al PATH.
- Ubuntu/Debian: `sudo apt install tesseract-ocr`
- macOS (Homebrew): `brew install tesseract`

Luego, en la carpeta del proyecto:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Configurar el token e iniciar

Linux/macOS:
```bash
export TELEGRAM_BOT_TOKEN="PEGA_AQUI_TU_TOKEN"
python bot.py
```

Windows PowerShell:
```powershell
$env:TELEGRAM_BOT_TOKEN="PEGA_AQUI_TU_TOKEN"
python bot.py
```

## 4. Usarlo
1. Abre tu bot en Telegram y pulsa Start.
2. Envíale una captura clara donde se vean los multiplicadores con `x`.
3. Revisa la lectura que devuelve.
4. Escribe `/confirm` si los valores son correctos o `/cancel` si no.
5. Usa `/stats` para consultar el resumen.
6. Usa `/reset` para borrar el historial del chat.

## Comandos
- `/start` o `/help`: instrucciones
- `/confirm`: guardar la última lectura detectada
- `/cancel`: descartar la última lectura
- `/stats`: estadísticas
- `/reset`: borrar el historial del chat

## Limitaciones y seguridad
- El OCR puede confundir números, por eso exige confirmación.
- Recorta la captura para que solo aparezca el historial de multiplicadores.
- La base SQLite se guarda localmente en `aviator_data.db`.
- No introduzcas contraseñas de Melbet ni compartas tu cuenta con el bot.
- Este proyecto no inicia sesión en Melbet, no apuesta y no accede a sus sistemas.
- Los porcentajes son históricos/descriptivos, no señales fiables de la siguiente ronda.
