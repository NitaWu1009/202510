# https://app.heptabase.com/w/e883e484ac976a12adad70806bcebf91636571f54e5ac126d6620641a0d71709
ARG VARIANT=3.13
FROM harbor.ap-mic.com/coder_base/apmic-python-${VARIANT}-slim:latest

# diff
# Caddy
COPY .devcontainer/Caddyfile /etc/caddy/Caddyfile

# Hasura
RUN curl -sL https://github.com/hasura/graphql-engine/raw/stable/cli/get.sh | VERSION=v2.33.0 bash

COPY .vscode/extensions.json extensions.json
# install recommended extensions
RUN awk '/"recommendations"/,/\]/{print}' extensions.json \
    | grep -o '".*\..*"' \
    | tr -d '"' \
    | xargs -I {} code --extensions-dir "${HOME}/.vscode-server/extensions" --install-extension {} \
    ; exit 0 

COPY requirements.txt requirements.txt
RUN pip3 install --upgrade pip setuptools \
    && pip3 install -r requirements.txt

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends unrtf libreoffice fonts-noto-cjk\
    && apt-get clean
USER apmic