ARG PYTHON_IMAGE=python:3.11-slim-bookworm
FROM ${PYTHON_IMAGE} AS build
ARG DEBIAN_MIRROR=https://deb.debian.org
RUN sed -i "s|http://deb.debian.org|${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources && apt-get -o Acquire::Retries=2 -o Acquire::https::Timeout=30 update && apt-get install -y --no-install-recommends build-essential default-libmysqlclient-dev pkg-config && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY requirements.txt .
ARG PIP_INDEX_URL=https://pypi.org/simple
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt
FROM ${PYTHON_IMAGE}
ARG DEBIAN_MIRROR=https://deb.debian.org
RUN sed -i "s|http://deb.debian.org|${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources && apt-get -o Acquire::Retries=2 -o Acquire::https::Timeout=30 update && apt-get install -y --no-install-recommends libmariadb3 && rm -rf /var/lib/apt/lists/* && useradd --uid 10001 --create-home app
WORKDIR /workspace
COPY --from=build /wheels /wheels
RUN pip install --no-index --no-cache-dir /wheels/* && rm -rf /wheels
COPY app app
COPY web web
RUN mkdir runtime && chown app:app runtime
USER app
ENV PORT=8000 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
ARG APP_SERVICE=profile
ENV SERVICE=${APP_SERVICE}
EXPOSE 8000
CMD ["sh","-c","exec gunicorn --bind 0.0.0.0:${PORT} --workers 1 --threads 1 --timeout 180 'app.server:create_app()'"]
