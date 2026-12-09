FROM ros:jazzy-ros-base

RUN apt-get update && apt-get install -y \
    python3-prometheus-client \
    python3-colcon-common-extensions \
    python3-pytest \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

CMD ["bash"]
