#!/usr/bin/env python3
"""Build the bitstream of the SoC with the PWM, without changing hipv/.

HIPV's FPGA flow, hipv/scripts/anvil_flow.py, builds what is in its own tree. This
script makes a copy of that tree in sim_build/fpga-tree/ and puts the files of
Exercises 7-9 in it:

    rtl/periph/pwm.sv              from 07-pwm/
    config/hipv_soc_pkg.sv         from 08-soc-integration/
    rtl/interconnect/obi_decoder.sv
    rtl/top/hipv_soc.sv
    fpga/anvil/top.sv, *.xdc       from 09-driver-fpga/fpga/ (PwmOut on LED9)
    scripts/anvil_flow.py          HIPV's, with pwm.sv added to its list of sources

Then it runs anvil_flow.py in the copy: directly if Anvil is installed (also inside
HIPV's container), otherwise in Docker (image $HIPV_DOCKER_IMAGE, default hipv-anvil; see hipv/docker/).

Usage:
    python3 fpga_flow.py build --firmware sim_build/board/build/pwmdemo.hex
    python3 fpga_flow.py build --firmware ... --use-ref    # 07/08 from solutions/
    python3 fpga_flow.py program                           # flash the last build
    python3 fpga_flow.py prepare --firmware ...            # only make the copy
"""

import argparse
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
HIPV = os.path.join(REPO, "hipv")
SOLUTIONS = os.path.join(REPO, "solutions")
TREE = os.path.join(HERE, "sim_build", "fpga-tree")

# file in the copy -> (participant's file, reference)
OVERRIDES = {
    "rtl/periph/pwm.sv": ("07-pwm/pwm.sv", "07-pwm/pwm.sv"),
    "config/hipv_soc_pkg.sv": ("08-soc-integration/hipv_soc_pkg.sv",
                               "08-soc-integration/hipv_soc_pkg.sv"),
    "rtl/interconnect/obi_decoder.sv": ("08-soc-integration/obi_decoder.sv",
                                        "08-soc-integration/obi_decoder.sv"),
    "rtl/top/hipv_soc.sv": ("08-soc-integration/hipv_soc.sv",
                            "08-soc-integration/hipv_soc.sv"),
}
BOARD_FILES = ["top.sv", "Nexys-A7-100T-Master.xdc", "Nexys-A7-50T-Master.xdc"]

# the line of anvil_flow.py after which pwm.sv joins the list of sources
FLOW_ANCHOR = '    "rtl/periph/gpio.sv",\n'
FLOW_LINE = '    "rtl/periph/pwm.sv",\n'


def die(msg):
    sys.exit(f"[ERROR] {msg}")


def make_tree(firmware, use_ref):
    if os.path.isdir(TREE):
        shutil.rmtree(TREE)
    skip = shutil.ignore_patterns("sim_build", "build", "__pycache__", "*.vcd")
    shutil.copytree(HIPV, TREE, ignore=skip)
    for dest, (own, ref) in OVERRIDES.items():
        src = os.path.join(SOLUTIONS, ref) if use_ref else os.path.join(REPO, own)
        shutil.copy(src, os.path.join(TREE, dest))
        print(f"  {dest:34s} <- {os.path.relpath(src, REPO)}")
    for name in BOARD_FILES:
        shutil.copy(os.path.join(HERE, "fpga", name), os.path.join(TREE, "fpga", "anvil", name))
    print(f"  {'fpga/anvil/top.sv, *.xdc':34s} <- 09-driver-fpga/fpga/")

    flow = os.path.join(TREE, "scripts", "anvil_flow.py")
    text = open(flow).read()
    if text.count(FLOW_ANCHOR) != 1:
        die("hipv/scripts/anvil_flow.py has changed: cannot find where to add pwm.sv")
    with open(flow, "w") as f:
        f.write(text.replace(FLOW_ANCHOR, FLOW_ANCHOR + FLOW_LINE))
    print(f"  {'scripts/anvil_flow.py':34s} <- hipv/, + rtl/periph/pwm.sv")

    if firmware:
        shutil.copy(firmware, os.path.join(TREE, "firmware.hex"))
        print(f"  {'firmware.hex':34s} <- {os.path.relpath(firmware, REPO)}")


def run_flow(flow_args):
    """Run anvil_flow.py in the copy: on the host if anvil is there, else in Docker."""
    # anvil on PATH, or where HIPV's Docker image puts it (we are inside the container)
    if shutil.which("anvil") or os.path.isfile(os.path.expanduser("~/opt/anvil/anvil.py")):
        cmd = [sys.executable, "scripts/anvil_flow.py"] + flow_args
        cwd = TREE
    else:
        if not shutil.which("docker"):
            die("neither anvil nor docker found; see hipv/docker/ and the README")
        image = os.environ.get("HIPV_DOCKER_IMAGE", "hipv-anvil")
        cmd = ["docker", "run", "--rm", "--platform", "linux/amd64",
               "-v", f"{TREE}:/work", "-w", "/work"]
        if flow_args[0] == "program":
            cmd += ["-v", "/dev:/dev", "--device-cgroup-rule=c 189:* rmw"]
        cmd += [image, "python3", "scripts/anvil_flow.py"] + flow_args
        cwd = None
    print("  $ " + " ".join(cmd))
    start = time.time()
    result = subprocess.run(cmd, cwd=cwd)
    minutes = (time.time() - start) / 60
    print(f"anvil_flow.py {flow_args[0]}: exit {result.returncode}, {minutes:.1f} min")
    return result.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["prepare", "build", "program"])
    ap.add_argument("--firmware", help="program image to bake into the bitstream")
    ap.add_argument("--use-ref", action="store_true",
                    help="take pwm.sv and the files of Exercise 8 from solutions/")
    ap.add_argument("--board", choices=["nexys-100t", "nexys-50t"],
                    help="target board (default: HIPV's, the Nexys A7-100T)")
    ap.add_argument("--no-clkgen", action="store_true",
                    help="no PLL: the SoC runs at 100 MHz (build software with "
                         "CPU_HZ=100000000)")
    args = ap.parse_args()

    if args.action == "program":
        if not os.path.isdir(TREE):
            die("no build yet: run `make fpga` first")
        sys.exit(run_flow(["program"]))

    if not args.firmware or not os.path.isfile(args.firmware):
        die("--firmware: no such file (run `make fw` first)")
    print(f"tree: {os.path.relpath(TREE, REPO)}")
    make_tree(os.path.abspath(args.firmware), args.use_ref)
    if args.action == "prepare":
        return
    flow_args = ["build", "--firmware", "firmware.hex"]
    if args.board:
        flow_args += ["--board", args.board]
    if args.no_clkgen:
        flow_args.append("--no-clkgen")
    sys.exit(run_flow(flow_args))


if __name__ == "__main__":
    main()
