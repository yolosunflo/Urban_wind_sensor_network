#!/bin/sh
# Starts the hosted dashboard (Dockerfile): registers the sensors, then runs the TTN receiver
# and the Streamlit dashboard side by side. If either stops, the container stops and Fly restarts it.
set -e
mkdir -p /data
cd /data                                         # the database (live.sqlite) is created here, on the disk

python /app/scripts/register_sensors.py /app/sensors.csv   # names and places of the nodes (safe to repeat)

python /app/main.py &
receiver=$!
streamlit run /app/uwsn/dashboard/app.py \
    --server.address=0.0.0.0 --server.port=8501 --server.headless=true &
dashboard=$!

# wait for the first of the two to exit, then stop the other so the whole machine restarts
while kill -0 "$receiver" 2>/dev/null && kill -0 "$dashboard" 2>/dev/null; do sleep 5; done
kill "$receiver" "$dashboard" 2>/dev/null || true
exit 1
