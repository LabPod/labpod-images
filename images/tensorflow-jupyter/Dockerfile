# LabPod TensorFlow + JupyterLab composite image (public, pull-only).
#
# Built and pushed to ghcr.io/labpod/tensorflow-jupyter:<cuda-tag> by
# .github/workflows/images.yml. Replaces the upstream
# jovyan-based quay.io/jupyter/tensorflow-notebook for LabPod's default
# "TensorFlow JupyterLab" template. LabPod runs it in Docker with the
# workspace owner's runtime UID/GID and sets the working directory to /work.
# code-server ships alongside JupyterLab so the workspace has a browser
# editor without a second image; LabPod starts it on demand like the others.
#
# CUDA pairing differs from the PyTorch image: tensorflow[and-cuda] bundles
# its CUDA user-space through pip nvidia-* wheels, so the effective CUDA
# runtime is pinned by the TensorFlow version, not by a per-CUDA wheel index.
# The nvidia/cuda base supplies a consistent system + forward-compat layout;
# TensorFlow loads most of its CUDA 12.x libs from the venv, but not all of
# them — cuSPARSE resolves to the base image's copy at runtime, so the base
# must stay a `-runtime` tag rather than a smaller `-base` one.
# The cu125 variant uses TensorFlow's CUDA 12.5+ wheels and an Ubuntu 24.04
# base. The Linux driver floor for CUDA 12 minor-version compatibility is
# 525.60.13, subject to the restrictions of that compatibility mode.
ARG CUDA_BASE_IMAGE=docker.io/nvidia/cuda:12.5.1-runtime-ubuntu24.04
FROM ${CUDA_BASE_IMAGE}

LABEL org.opencontainers.image.description="LabPod TensorFlow + JupyterLab workspace image with CUDA, TensorBoard, code-server, and common scientific Python tools."

ENV DEBIAN_FRONTEND=noninteractive \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:${PATH}"
ARG TF_VERSION=2.22.1
# Keep cuDNN 9.10.2.21 for Pascal GPUs. Newer cuDNN releases can fail on
# convolution and pooling even when TensorFlow discovers the GPU and runs
# matrix multiplication. Exercise both operations on Pascal before raising
# this pin.
ARG CUDNN_VERSION=9.10.2.21
ARG CODE_SERVER_VERSION=4.118.0
ARG CODE_SERVER_SHA256_AMD64=fe2988f313c9047c1e1ccccee10ad8ccf2813b66a02c146e7d4fd2a3f7e2dc81
ARG CODE_SERVER_SHA256_ARM64=81fa5486a674428507cfb68025764646bdb99c345b8ca798fd94a13ea056eeb3

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        git \
        htop \
        iproute2 \
        jq \
        less \
        nano \
        openssh-client \
        python3 \
        python3-venv \
        rsync \
        tmux \
        tree \
        unzip \
        vim \
        wget \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv "$VIRTUAL_ENV" \
    && python3 -m pip install --no-cache-dir uv \
    && uv --version

# TensorFlow's and-cuda extra pulls the matching nvidia-* CUDA wheels, so the
# bundled CUDA runtime tracks the TensorFlow version instead of PyPI defaults.
# The cuDNN pin goes to the resolver alongside TensorFlow rather than being
# force-installed afterwards, so a future TF whose cuDNN floor rises above the
# pin fails the build loudly instead of silently resolving past it.
# NumPy 2.6 turns issubdtype into a builtin that TensorFlow 2.22.1 cannot
# annotate during import. TensorBoard is an explicit launcher dependency
# and provides tf.summary and the Keras TensorBoard callback.
RUN uv pip install --no-cache "tensorflow[and-cuda]==${TF_VERSION}" \
        "nvidia-cudnn-cu12==${CUDNN_VERSION}" \
        "numpy<2.6" \
        jupyterlab \
        ipywidgets \
        jupyter-resource-usage \
        tensorboard \
        pandas \
        scikit-learn \
        matplotlib

# cuDNN is the one dependency whose version silently decides whether this image
# works on Pascal, so assert the resolved version rather than trusting the
# resolver. Runs on any machine -- it reads metadata, no GPU needed -- which is
# what makes it a usable CI gate against the weekly rebuild drifting again.
RUN installed="$(python3 -c 'import importlib.metadata as m; print(m.version("nvidia-cudnn-cu12"))')" \
    && if [ "$installed" != "${CUDNN_VERSION}" ]; then \
         echo "cuDNN pin violated: wanted ${CUDNN_VERSION}, resolved $installed" >&2; \
         exit 1; \
       fi \
    && echo "cuDNN pinned at $installed"

# code-server (browser VS Code) so the workspace has a real editor next to
# JupyterLab. The .deb bundles its own Node, so it is independent of
# /opt/venv. Pinned + sha256-verified; scripts/bump-image-pins.py rewrites
# the version and both digests across every image that carries this block.
RUN arch="$(dpkg --print-architecture)" \
    && case "$arch" in \
        amd64) code_server_sha256="$CODE_SERVER_SHA256_AMD64" ;; \
        arm64) code_server_sha256="$CODE_SERVER_SHA256_ARM64" ;; \
        *) echo "unsupported architecture: $arch" >&2; exit 1 ;; \
    esac \
    && code_server_deb="code-server_${CODE_SERVER_VERSION}_${arch}.deb" \
    && code_server_url="https://github.com/coder/code-server/releases/download/v${CODE_SERVER_VERSION}/${code_server_deb}" \
    && curl -fsSL "$code_server_url" -o "/tmp/${code_server_deb}" \
    && echo "${code_server_sha256}  /tmp/${code_server_deb}" | sha256sum -c - \
    && apt-get update \
    && apt-get install -y --no-install-recommends "/tmp/${code_server_deb}" \
    && rm -f "/tmp/${code_server_deb}" \
    && rm -rf /var/lib/apt/lists/*

# CPU execution catches broken TensorFlow installs on pull requests. Real-GPU
# cuDNN compatibility remains a hardware acceptance gate.
RUN CUDA_VISIBLE_DEVICES=-1 PYTHONDONTWRITEBYTECODE=1 python3 -c \
      'import tensorflow as tf; x=tf.ones((1, 4, 4, 1)); y=tf.keras.layers.Conv2D(1, 2)(x); assert tuple(y.shape) == (1, 3, 3, 1)' \
    && jupyter lab --version \
    && tensorboard --version \
    && code-server --version

WORKDIR /work
EXPOSE 8888 6006 8080

# LabPod starts JupyterLab, TensorBoard, and code-server on demand through
# `docker exec`. Docker's `--init` reaps exited child processes.
ENTRYPOINT ["sleep", "infinity"]
