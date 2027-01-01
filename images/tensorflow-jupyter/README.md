# TensorFlow + JupyterLab image

This directory builds LabPod's TensorFlow + JupyterLab image. It is a
long-running workspace image: JupyterLab, TensorBoard, and code-server are
started on demand, while the image's default process is `sleep infinity`.

## Published variants

The GitHub Actions workflow publishes Linux `amd64` images to
`ghcr.io/labpod/tensorflow-jupyter` using the following matrix:

| Image tag | CUDA runtime base | CUDA 12 Linux driver floor | Python | TensorFlow | cuDNN |
| --- | --- | --- | --- | --- | --- |
| `v3-cu125` | CUDA 12.5.1 on Ubuntu 24.04 | >= 525.60.13 | 3.12 | 2.22.1 | 9.10.2.21 |
| `v2-cu125` | CUDA 12.5.1 on Ubuntu 24.04 | >= 525.60.13 | 3.12 | 2.21.0 | 9.10.2.21 |

TensorFlow's `and-cuda` extra installs CUDA 12 user-space libraries as Python
wheels. The driver floor in the table is for CUDA minor-version compatibility,
which has feature restrictions. The cuDNN pin retains Pascal support. Newer
cuDNN releases can fail on Pascal during convolution and pooling even when the
GPU is visible to TensorFlow.

`v2-cu125` remains available for workspaces pinned to TensorFlow 2.21.0.
TensorBoard is installed explicitly in both tags.
`v3-cu125` uses NumPy below 2.6 because TensorFlow 2.22.1 fails to import
with NumPy 2.6.0.

## Runtime model

- LabPod runs the Docker container with the workspace owner's runtime UID/GID
  and provides a writable home directory and `/work`.
- The image contains CUDA user-space libraries (bundled by
  `tensorflow[and-cuda]`), not an NVIDIA kernel driver. The host must provide a
  compatible NVIDIA driver and make the GPU available to the Docker workspace.
- Python packages live in `/opt/venv`; it is first on `PATH`, so `python3`,
  `pip`, `jupyter`, and `tensorboard` use the image environment without
  modifying Ubuntu's system Python.
- The image is published only for `linux/amd64`. The CUDA base images may
  support other architectures, but they are not built or published by this
  workflow.
- Release tags are immutable. Unique weekly rebuild tags expose upstream
  dependency drift without changing an installed lab's environment.
- code-server (browser VS Code, container port `8080`) is installed from the
  upstream `.deb`, pinned by version and verified against a sha256 recorded in
  the Dockerfile. It bundles its own Node runtime and does not use `/opt/venv`.
  `scripts/bump-image-pins.py` bumps every carrying image together and advances
  the immutable release prefix. code-server writes user data (settings, installed
  extensions) under `$HOME`, so those persist only when the workspace's home
  directory is on persistent storage.
- After allocating a GPU, confirm `tf.config.list_physical_devices('GPU')` lists
  it before starting long-running training — an empty list means TensorFlow fell
  back to CPU.

For driver compatibility, consult NVIDIA's [CUDA compatibility guide](https://docs.nvidia.com/deploy/cuda-compatibility/) and the [CUDA 12.5.1 release notes](https://docs.nvidia.com/cuda/archive/12.5.1/cuda-toolkit-release-notes/index.html).
For TensorFlow's tested build configuration (CUDA / cuDNN / Python versions), see the [TensorFlow GPU install guide](https://www.tensorflow.org/install/pip) and the [tested build configurations](https://www.tensorflow.org/install/source#gpu).
For GPU compute capabilities, see NVIDIA's [CUDA GPUs reference](https://developer.nvidia.com/cuda-gpus).

## Local build

Build the image with its default arguments (the `cu125` variant):

```sh
docker build -t tensorflow-jupyter:cu125 .
```

From the repository root, use this image directory as the build context:

```sh
docker build -t tensorflow-jupyter:cu125 images/tensorflow-jupyter
```

The release build uses `CUDA_BASE_IMAGE`, `TF_VERSION`, and `CUDNN_VERSION` from
`.github/image-matrix.json`.
