# Setup

Do this **before the workshop**. It takes 15–30 minutes on Linux, longer if you build
the Docker image.

You need:

| Tool | Version | For |
|---|---|---|
| `git`, `make`, Python | Python 3.10 or newer | everything |
| Verilator | 5.036 or newer | simulation, every exercise |
| cocotb | 2.0 or newer (Python package) | the tests, every exercise |
| GTKWave or Surfer | any | looking at waveforms |
| RISC-V GCC | any bare-metal RV32I GCC | Exercise 9 |
| Docker | any | Exercise 9, the FPGA build; or for everything (route B) |

Get the exercises:

```sh
git clone https://github.com/RatkoFri/riscv-hipv-exercises.git
cd riscv-hipv-exercises
```

Then choose **one** of the two routes.

## Route A: tools on your computer (Linux, or WSL on Windows)

**Verilator.** Your distribution's package may be too old: check with
`verilator --version`. If it is older than 5.036, install a recent build, for example
from the [OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build), or build it
from source following the [Verilator manual](https://verilator.org/guide/latest/install.html).

**cocotb**, in a Python environment inside the repository:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r hipv/requirements.txt
```

Activate the environment (`source .venv/bin/activate`) in every new terminal.

**RISC-V GCC**, for Exercise 9. On Debian or Ubuntu:

```sh
sudo apt install gcc-riscv64-unknown-elf
```

The default compiler name is `riscv64-unknown-elf-gcc`. If yours has another prefix,
pass it to `make`, for example `make CROSS=riscv-none-elf-`.

**A waveform viewer**: `sudo apt install gtkwave`, or
[Surfer](https://surfer-project.org/).

## Route B: everything in Docker (Linux, macOS, Windows)

HIPV has a Docker image with every tool: Verilator, cocotb, RISC-V GCC, and the FPGA
tools. Download it once (several GB) and give it the short name the scripts use:

```sh
docker pull ghcr.io/ratkofri/hipv-anvil:2026.12
docker tag ghcr.io/ratkofri/hipv-anvil:2026.12 hipv-anvil
```

The user in this image has the user ID 1000, which is the usual ID of the first user on
Linux. If `id -u` prints another number on your Linux computer, files written in
`/work` would belong to someone else: build the image yourself instead. That took
10 minutes on a 24-core computer with a fast network, and takes longer on a laptop:

```sh
make -C hipv docker-build
```

Then open a shell in the container, with this repository in `/work`:

```sh
scripts/docker.sh
```

All `make` commands of the exercises work in that shell. A waveform viewer still runs
on your computer: open the `.vcd` files there.

## Check

```sh
cd 00-getting-started
make SOLUTION=1
```

The summary at the end must show three `PASS` lines. If it does, you are ready.

## The FPGA board

Only for Exercise 9, and only if you have a Digilent Nexys A7 board. The FPGA tools
run in the Docker image of route B, so download that image even if you use route A for
everything else.

| Your computer | Programming the board |
|---|---|
| Linux | `make program` in Exercise 9: the container sees the USB port |
| Windows, WSL | Docker cannot reach USB. Install `openFPGALoader` on Windows and run it there on the bitstream (command below), or attach the board to WSL with `usbipd-win` |
| macOS | Docker cannot reach USB. `brew install openfpgaloader`, then `make program-host` |

Programming from the host by hand, from the repository root, after `make fpga`:

```sh
openFPGALoader -b nexys_a7_100 09-driver-fpga/sim_build/fpga-tree/build/anvil-work/build/nexys4ddr/top.bit
```

The FPGA tools are x86-64 programs. On a Mac with Apple silicon, Docker runs them in
emulation, which is slow.

Without a board, you do every step up to programming in simulation. The board step is
shown live in the workshop.
