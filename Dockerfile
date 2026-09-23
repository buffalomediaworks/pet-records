# Railway / any container host. Stage 1 builds docs/ from the YAML; stage 2
# serves it with Caddy. Nothing from stage 1 except docs/ ships in the image,
# so source-records/ (if present locally) never leaves the build stage.

FROM python:3.12-slim AS build
WORKDIR /src
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY build.py site.yaml ./
COPY templates/ templates/
COPY pets/ pets/
RUN python build.py --check && python build.py

FROM caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /src/docs /srv
# Railway injects PORT; default for local `docker run -p 8080:8080`.
ENV PORT=8080
EXPOSE 8080
