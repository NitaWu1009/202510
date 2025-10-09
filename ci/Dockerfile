FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Taipei

ARG USERNAME=apmic
ARG USER_UID=1000
ARG USER_GID=$USER_UID

WORKDIR /app
COPY . .

RUN groupmod --gid $USER_GID $USERNAME \
    && usermod --uid $USER_UID --gid $USER_GID $USERNAME \
    && chown -R $USER_UID:$USER_GID /home/$USERNAME \
    && chown -R $USER_UID:$USER_GID /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends apt-utils=2.6.1 \
    && apt-get install -y build-essential=12.9 \
    tzdata=2024b-0+deb12u1 \
    nano=7.2-1+deb12u1 \
    git=1:2.39.5-0+deb12u1 \
    iputils-ping=3:20221126-1+deb12u1 \
    tmux=3.3a-3 \
    curl=7.88.1-10+deb12u8 \
    unrtf=0.21.10-clean-1 \
    libreoffice=4:7.4.7-1+deb12u8 \
    postgresql-client=15+248 \
    sshpass=1.09-1+b1 \
    fonts-noto-cjk=1:20220127+repack1-1 \
    && rm -v /etc/localtime \
    && ln -svnf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone

# Hasura
RUN curl -sL https://github.com/hasura/graphql-engine/raw/stable/cli/get.sh | VERSION=v2.33.0 bash

# diff

ARG STAGE=dev
ENV STAGE=dev

WORKDIR /app
COPY . .
RUN pip3 install --upgrade pip setuptools \
    && pip3 install -r requirements.txt

USER $USERNAME

EXPOSE 8000
# CMD [ "uvicorn", "app.main:app", "--host=0.0.0.0", "--port", "8000", "--workers", "2" ]

CMD [ "/bin/bash", "ci/run-server.sh", "uvicorn" ]
