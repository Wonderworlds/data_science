FROM ghcr.io/astral-sh/uv:alpine

WORKDIR /app

COPY . .

CMD ["tail", "-f", "/dev/null"]