#!/bin/bash

if [ "$(id -u)" -ne 0 ]; then
    echo "You must run this script as root!"
    exit 1
fi

if [[ "$1" == "uvicorn" || "$1" == "gunicorn" ]]; then
    workdir=$PWD
    cd app
    until psql $POSTGRES_URI -c '\q'; do
        echo >&2 "Postgres is unavailable - sleeping"
        sleep 1
    done

    cd $workdir/hasura

    hasura migrate apply \
        --endpoint=$HASURA_ENDPOINT \
        --admin-secret=$SECRETS_HASURA \
        --database-name=all

    hasura metadata apply \
        --endpoint=$HASURA_ENDPOINT \
        --admin-secret=$SECRETS_HASURA
    until curl -sf "$HASURA_ENDPOINT/healthz"; do
        echo >&2 "Hasura is unavailable - sleeping"
        sleep 1
    done

    cd $workdir
    # until curl -sf http://elasticsearch:9200; do
    #     echo >&2 "Elasticsearch is unavailable - sleeping"
    #     sleep 1
    # done

    if [[ "$1" == "uvicorn" ]]; then
        exec uvicorn app.main:app \
            --host=0.0.0.0 \
            --port=8000 \
            --proxy-headers \
            --forwarded-allow-ips='*'
    elif [[ "$1" == "gunicorn" ]]; then
        exec gunicorn app.main:app \
            --log-level=debug \
            --bind=0.0.0.0:8000 \
            --timeout 10800 \
            --workers=5 \
            --worker-class=uvicorn.workers.UvicornWorker \
            --config ci/uvicorn-config.py
    fi
elif [[ "$1" == "arq" ]]; then
    exec arq app.tasks.WorkerSettings
else
    echo "usage: run-server.sh [uvicorn|gunicorn|arq]"
    exit 1
fi