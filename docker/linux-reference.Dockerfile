# Linux scientific reference toolchain. The base image is pinned by digest;
# Open Babel 2.4.1 and JsonCpp 1.7.4 are built from immutable upstream commits
# because Pharmer uses the Open Babel 2 API and GNU C++98-era JsonCpp interface.
FROM ubuntu:22.04@sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb

ARG UBUNTU_SNAPSHOT=20261202T000000Z
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN sed -i \
        -e "s|http://archive.ubuntu.com/ubuntu/|https://snapshot.ubuntu.com/ubuntu/${UBUNTU_SNAPSHOT}/|g" \
        -e "s|http://security.ubuntu.com/ubuntu/|https://snapshot.ubuntu.com/ubuntu/${UBUNTU_SNAPSHOT}/|g" \
        /etc/apt/sources.list \
    && rm -rf /var/lib/apt/lists/* \
    && for attempt in 1 2 3 4 5; do \
        if apt-get -o Acquire::Retries=3 update && \
            apt-get -o Acquire::Retries=3 install -y --no-install-recommends \
            build-essential \
            cmake \
            git \
            libboost-chrono-dev \
            libboost-date-time-dev \
            libboost-filesystem-dev \
            libboost-iostreams-dev \
            libboost-serialization-dev \
            libboost-system-dev \
            libboost-thread-dev \
            libcurl4-openssl-dev \
            libeigen3-dev \
            libxml2-dev \
            pkg-config \
            python3 \
            zlib1g-dev; then \
            break; \
        fi; \
        if [ "$attempt" -eq 5 ]; then exit 1; fi; \
        echo "Pinned Ubuntu snapshot unavailable; retrying apt install ($attempt/5)"; \
        sleep "$((attempt * 10))"; \
    done \
    && rm -rf /var/lib/apt/lists/*

RUN git init /tmp/openbabel \
    && git -C /tmp/openbabel remote add origin https://github.com/openbabel/openbabel.git \
    && git -C /tmp/openbabel fetch --depth 1 origin 701f6049c483b1349118c2ff736a7f609a84dedd \
    && git -C /tmp/openbabel checkout FETCH_HEAD \
    && cmake -S /tmp/openbabel -B /tmp/openbabel/build \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/opt/openbabel \
        -DBUILD_GUI=OFF \
        -DENABLE_TESTS=OFF \
        -DPYTHON_BINDINGS=OFF \
        -DPERL_BINDINGS=OFF \
        -DRUBY_BINDINGS=OFF \
    && cmake --build /tmp/openbabel/build --parallel 2 \
    && cmake --install /tmp/openbabel/build \
    && rm -rf /tmp/openbabel

RUN git init /tmp/jsoncpp \
    && git -C /tmp/jsoncpp remote add origin https://github.com/open-source-parsers/jsoncpp.git \
    && git -C /tmp/jsoncpp fetch --depth 1 origin 48d2a69d47bbf92337a09fc1672e1bad39fdde86 \
    && git -C /tmp/jsoncpp checkout FETCH_HEAD \
    && cmake -S /tmp/jsoncpp -B /tmp/jsoncpp/build \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/opt/jsoncpp \
        -DBUILD_SHARED_LIBS=ON \
        -DJSONCPP_WITH_TESTS=OFF \
    && cmake --build /tmp/jsoncpp/build --parallel 2 \
    && cmake --install /tmp/jsoncpp/build \
    && rm -rf /tmp/jsoncpp

ENV PKG_CONFIG_PATH=/opt/jsoncpp/lib/pkgconfig:/opt/openbabel/lib/pkgconfig
ENV LD_LIBRARY_PATH=/opt/jsoncpp/lib:/opt/openbabel/lib
ENV BABEL_DATADIR=/opt/openbabel/share/openbabel/2.4.1

WORKDIR /src
