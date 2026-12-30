# kong:3.9.5 multi-arch index (linux/amd64, linux/arm64/v8). USER, HEALTHCHECK and STOPSIGNAL come from it.
# caps.sh, tls.sh, logs.sh and compose.sh ran without the last two ENV keys; fix.sh ran with them.
FROM kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
COPY --chmod=0755 entrypoint.sh /opt/kong/entrypoint.sh
COPY --chmod=0644 kong.yml.tmpl /opt/kong/kong.yml.tmpl
ENV KONG_DATABASE=off \
    KONG_PLUGINS=bundled \
    KONG_PROXY_LISTEN=0.0.0.0:8000 \
    KONG_ADMIN_LISTEN=off \
    KONG_STATUS_LISTEN=0.0.0.0:8100 \
    KONG_PROXY_ACCESS_LOG=off \
    KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m \
    KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m \
    KONG_NGINX_PROXY_PROXY_SSL_VERIFY=on \
    KONG_NGINX_PROXY_PROXY_SSL_TRUSTED_CERTIFICATE=/etc/ssl/certs/ca-certificates.crt \
    KONG_NGINX_PROXY_PROXY_SSL_VERIFY_DEPTH=5 \
    KONG_ANONYMOUS_REPORTS=off \
    KONG_NGINX_LOCATION_ERROR_LOG="logs/error.log crit"
USER kong
ENTRYPOINT ["/opt/kong/entrypoint.sh"]
