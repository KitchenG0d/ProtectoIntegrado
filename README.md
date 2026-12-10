# Sistema de Cotizaciones (Django)

Aplicación web en Django para gestión de trabajos, cotizaciones, clientes y generación de PDFs con envío de notificaciones por correo.

## Configuración local

1. Crea un entorno virtual e instala las dependencias:
   ```bash
   pip install -r "Cotizaciones v2 - copia/requerimientos.txt"
   ```
2. Configura tus variables de entorno tomando como referencia `.env.example` (`DJANGO_SECRET_KEY`, `DB_*`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`).
3. Ejecuta las migraciones y levanta el servidor:
   ```bash
   cd "Cotizaciones v2 - copia"
   python manage.py migrate
   python manage.py runserver
   ```
