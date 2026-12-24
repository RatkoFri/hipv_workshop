#!/usr/bin/env bash
#
# Start the HIPV tools container with THIS repository mounted at /work.
# Same as hipv/docker/run.sh, which mounts only hipv/.
#
#   scripts/docker.sh                          # interactive shell
#   scripts/docker.sh make -C 00-getting-started   # one command, then exit
#
# The image is built once with `make -C hipv docker-build` (several GB). Set
# HIPV_DOCKER_IMAGE to use another image name.
#
# Linux: USB devices (the FPGA board) are visible in the container.
# macOS and Windows: Docker cannot reach USB; program the board from the host
# with openFPGALoader (make program-host in 09-driver-fpga).

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE="${HIPV_DOCKER_IMAGE:-hipv-anvil}"

# the F4PGA conda packages and sv2v binary are x86-64 only
args=(--rm --platform linux/amd64 -v "$ROOT":/work -w /work)
if [ -t 0 ] && [ -t 1 ]; then
  args+=(-it)
fi

if [ "$(uname -s)" = Linux ]; then
  # raw USB (openFPGALoader), USB-serial and CDC-ACM, as in hipv/docker/run.sh
  args+=(-v /dev:/dev
         --device-cgroup-rule='c 189:* rmw'
         --device-cgroup-rule='c 188:* rmw'
         --device-cgroup-rule='c 166:* rmw')
fi

if [ $# -eq 0 ]; then
  set -- bash
fi

exec docker run "${args[@]}" "$IMAGE" "$@"
