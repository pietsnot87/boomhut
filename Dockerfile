# Henk Basis — image met alleen Python en de pakketten. De code komt als alleen-lezen volume binnen (besluit U1),
# dus na een codewijziging volstaat een herstart. Opnieuw bouwen alleen na een wijziging hierin of in requirements.txt.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Europe/Amsterdam \
    DATA=/data

RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Ook in de image, zodat hij zonder volume kan draaien (bijv. om te testen). Het volume in compose gaat voor.
COPY wsgi.py ./
COPY app ./app

# Draait als root: dan werkt schrijven naar data/ ongeacht de rechten op de NAS-share (les Nightbites).
EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/gezond', timeout=4).status == 200 else 1)"

# 2 workers. De geheime sleutel komt uit .env of uit data/geheim.sleutel, gedeeld door beide workers.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "60", "--forwarded-allow-ips", "*", "--access-logfile", "-", "wsgi:app"]
