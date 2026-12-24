# syntax=docker/dockerfile:1
FROM rust:1.100-slim-trixie AS build
WORKDIR /src
COPY . .
RUN --mount=type=cache,target=/usr/local/cargo/registry --mount=type=cache,target=/usr/local/cargo/git \
    --mount=type=cache,target=/src/target \
    cargo build --locked --release -p mimvox-server -p mimvox-mcp \
    && install -D -t /out target/release/mimvox-server target/release/mimvox-mcp

FROM debian:trixie-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl libgomp1 python3 tini \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv
COPY --from=build /out/ /usr/local/bin/
COPY engine/src /usr/local/lib/mimvox/engine/src
COPY engine/vendor /usr/local/lib/mimvox/engine/vendor
COPY presets /usr/local/lib/mimvox/presets
COPY tools/setup /usr/local/lib/mimvox/tools/setup
COPY COMMERCIAL-LICENSE.md DISCLAIMER.md LICENSE.md THIRD_PARTY_NOTICES.md /usr/local/lib/mimvox/
COPY docker/entrypoint.sh /usr/local/bin/mimvox-docker
RUN useradd --create-home --uid 1000 mimvox && install -d -o mimvox -g mimvox /data
ENV MIMVOX_DATA=/data MIMVOX_COMPONENTS=omnivoice XDG_CACHE_HOME=/data/cache XDG_CONFIG_HOME=/data/config PYTHONDONTWRITEBYTECODE=1
USER mimvox
VOLUME /data
EXPOSE 8765
# The first start downloads the engine and the models.
HEALTHCHECK --start-period=2h --interval=30s --timeout=5s \
    CMD curl -fsS -o /dev/null -H "Authorization: Bearer ${MIMVOX_API_TOKEN:-$(cat /data/api/token)}" http://127.0.0.1:8765/health
ENTRYPOINT ["tini", "--", "mimvox-docker"]
