# syntax=docker/dockerfile:1
# BasisPulse AI — frontend: PHOSPHOR-styled single-page dashboard served by nginx-unprivileged.
FROM nginxinc/nginx-unprivileged:1.31.7-alpine3.24
USER root
RUN apk --no-cache upgrade
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html /usr/share/nginx/html/index.html
USER 101
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1
