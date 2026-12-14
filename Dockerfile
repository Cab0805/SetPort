FROM node:22-bookworm-slim AS node
FROM python:3.12-slim-bookworm
COPY --from=node /usr/local/bin/node /usr/local/bin/node
WORKDIR /app
COPY src/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 setport
COPY --chown=10001:10001 src/ ./
USER setport
ENV PORT=3000
EXPOSE 3000
CMD ["python", "web.py"]
