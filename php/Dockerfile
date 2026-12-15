FROM php:8.3-apache

# Bootstrap (solo el CSS) se descarga al construir la imagen y queda dentro del contenedor
RUN mkdir -p /var/www/html/assets \
    && curl -fsSL https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css \
       -o /var/www/html/assets/bootstrap.min.css

COPY src/ /var/www/html/
