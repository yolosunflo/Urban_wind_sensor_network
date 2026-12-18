# One container for the hosted dashboard: the TTN receiver (main.py) and the Streamlit dashboard,
# sharing one SQLite database on the persistent disk mounted at /data (see fly.toml).
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# Streamlit reads .streamlit/config.toml from the folder it runs in; the programs run from /data
# (so the database lands on the disk), so the theme is installed as the global config instead.
RUN mkdir -p /root/.streamlit && cp .streamlit/config.toml /root/.streamlit/config.toml \
    && chmod +x start.sh

ENV UWSN_MODE=live PYTHONUNBUFFERED=1
EXPOSE 8501
CMD ["/app/start.sh"]
