# Tests for Exercise 2: the control decoder idudec on its own.
#
# For every opcode the test checks only the signals that matter for that
# instruction. A '-' in the README table (don't care) is not checked: for
# example, a store writes no register, so its ResultSrcD may be anything.

import cocotb
from hipvpkg import (ALU, ALU_NAME, IMM_B, IMM_I, IMM_J, IMM_NAME, IMM_S, IMM_U, OP,
                     RESULT_ALU, RESULT_MEM, RESULT_NAME, RESULT_PC4, SRCA_NAME,
                     SRCA_PC, SRCA_RF, SRCA_ZERO)
from tbutil import label, read, settle

NAMES = {"ImmSrcD": IMM_NAME, "ResultSrcD": RESULT_NAME, "ALUSrcAD": SRCA_NAME,
         "ALUControlD": ALU_NAME}


def show(signal, value):
    return NAMES.get(signal, {}).get(value, str(value))


async def decode(dut, op, funct3=0, funct7b5=0):
    dut.OpD.value = OP[op]
    dut.Funct3D.value = funct3
    dut.Funct7b5D.value = funct7b5
    await settle()


async def check_row(dut, step, op, expected, funct3=0, funct7b5=0, what=None):
    await decode(dut, op, funct3, funct7b5)
    for signal, value in expected.items():
        got = read(getattr(dut, signal))
        assert got == value, (
            f"{label(step)}: {signal} for {what or 'OP_' + op}: expected {show(signal, value)}, "
            f"got {show(signal, got)}"
        )


NONE = {"RegWriteD": 0, "MemWriteD": 0, "BranchD": 0, "JumpD": 0, "JalrD": 0}


@cocotb.test()
async def test_rtype_load_rows(dut):
    """R-type and load rows (given)."""
    await check_row(dut, "Given", "RTYPE", {**NONE, "RegWriteD": 1, "ALUSrcAD": SRCA_RF,
                    "ALUSrcBD": 0, "ResultSrcD": RESULT_ALU}, what="add (OP_RTYPE)")
    await check_row(dut, "Given", "LOAD", {**NONE, "RegWriteD": 1, "ImmSrcD": IMM_I,
                    "ALUSrcAD": SRCA_RF, "ALUSrcBD": 1, "ResultSrcD": RESULT_MEM,
                    "ALUControlD": ALU["ADD"]}, funct3=0b010, what="lw (OP_LOAD)")


@cocotb.test()
async def test_unknown_opcode_is_nop(dut):
    """An unknown opcode writes nothing and changes no control flow (given default)."""
    for op in (0b0001111, 0b1110011, 0b0000000):   # fence, system, all zeros
        dut.OpD.value = op
        dut.Funct3D.value = 0
        dut.Funct7b5D.value = 0
        await settle()
        for signal in NONE:
            got = read(getattr(dut, signal))
            assert got == 0, f"Given: {signal} for unknown opcode {op:07b}: expected 0, got {got}"


@cocotb.test()
async def test_ialu_row(dut):
    """addi, andi, slli, srai: I-type ALU instructions."""
    base = {**NONE, "RegWriteD": 1, "ImmSrcD": IMM_I, "ALUSrcAD": SRCA_RF, "ALUSrcBD": 1,
            "ResultSrcD": RESULT_ALU}
    await check_row(dut, 2, "IALU", {**base, "ALUControlD": ALU["ADD"]}, 0b000, 0,
                    "addi (OP_IALU, funct3=000)")
    await check_row(dut, 2, "IALU", {**base, "ALUControlD": ALU["AND"]}, 0b111, 0,
                    "andi (OP_IALU, funct3=111)")
    await check_row(dut, 2, "IALU", {**base, "ALUControlD": ALU["SLL"]}, 0b001, 0,
                    "slli (OP_IALU, funct3=001)")
    await check_row(dut, 2, "IALU", {**base, "ALUControlD": ALU["SRA"]}, 0b101, 1,
                    "srai (OP_IALU, funct3=101, funct7[5]=1)")


@cocotb.test()
async def test_store_row(dut):
    """sw: address rs1 + imm (S format), write memory, no register."""
    await check_row(dut, 2, "STORE", {**NONE, "MemWriteD": 1, "ImmSrcD": IMM_S,
                    "ALUSrcAD": SRCA_RF, "ALUSrcBD": 1, "ALUControlD": ALU["ADD"]},
                    0b010, 0, "sw (OP_STORE)")


@cocotb.test()
async def test_branch_row(dut):
    """beq: BranchD, B format, no register write."""
    await check_row(dut, 2, "BRANCH", {**NONE, "BranchD": 1, "ImmSrcD": IMM_B},
                    0b000, 0, "beq (OP_BRANCH)")


@cocotb.test()
async def test_jal_jalr_rows(dut):
    """jal: J format, rd = PC+4. jalr: target rs1 + imm on the ALU, rd = PC+4."""
    await check_row(dut, 2, "JAL", {**NONE, "JumpD": 1, "RegWriteD": 1, "ImmSrcD": IMM_J,
                    "ResultSrcD": RESULT_PC4}, what="jal (OP_JAL)")
    await check_row(dut, 2, "JALR", {**NONE, "JalrD": 1, "RegWriteD": 1, "ImmSrcD": IMM_I,
                    "ALUSrcAD": SRCA_RF, "ALUSrcBD": 1, "ALUControlD": ALU["ADD"],
                    "ResultSrcD": RESULT_PC4}, what="jalr (OP_JALR)")


@cocotb.test()
async def test_lui_auipc_rows(dut):
    """lui: 0 + imm. auipc: PC + imm. Both U format, result from the ALU."""
    base = {**NONE, "RegWriteD": 1, "ImmSrcD": IMM_U, "ALUSrcBD": 1,
            "ALUControlD": ALU["ADD"], "ResultSrcD": RESULT_ALU}
    await check_row(dut, 2, "LUI", {**base, "ALUSrcAD": SRCA_ZERO}, what="lui (OP_LUI)")
    await check_row(dut, 2, "AUIPC", {**base, "ALUSrcAD": SRCA_PC}, what="auipc (OP_AUIPC)")


@cocotb.test()
async def test_sub_only_in_rtype(dut):
    """sub is R-type with funct7[5]=1; addi with a negative immediate is still an add."""
    await check_row(dut, "Challenge", "RTYPE", {"ALUControlD": ALU["SUB"]}, 0b000, 1,
                    "sub (OP_RTYPE, funct3=000, funct7[5]=1)")
    await check_row(dut, "Challenge", "RTYPE", {"ALUControlD": ALU["ADD"]}, 0b000, 0,
                    "add (OP_RTYPE, funct3=000, funct7[5]=0)")
    await check_row(dut, "Challenge", "IALU", {"ALUControlD": ALU["ADD"]}, 0b000, 1,
                    "addi x1, x0, -1 (OP_IALU, funct3=000, instruction bit 30 = 1)")
