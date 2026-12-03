FROM composer:2.10.2@sha256:d020706319701a44468968321dccd0fce6620190159a7a9ec195d78e6e971c71 AS composer
FROM php:8.5.13-cli-alpine@sha256:b9d7db51a2b83c41420ba04de0b90e6078d4b6440e5cc480fc4dc51b18e0b6db

WORKDIR /app
COPY --from=composer /usr/bin/composer /usr/bin/composer
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-interaction --no-progress --prefer-dist

COPY bootstrap ./bootstrap
COPY public ./public
COPY routes ./routes
RUN mkdir -p bootstrap/cache storage/framework/views storage/logs

ENV APP_ENV=local LOG_CHANNEL=stderr
CMD ["php", "-S", "0.0.0.0:8080", "-t", "public", "public/index.php"]
