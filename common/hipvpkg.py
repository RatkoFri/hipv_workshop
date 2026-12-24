"""Control encodings of HIPV, a copy of hipv/config/hipv_pkg.sv for the tests."""

ALU = {"ADD": 0, "SUB": 1, "SLL": 2, "SLT": 3, "SLTU": 4,
       "XOR": 5, "SRL": 6, "SRA": 7, "OR": 8, "AND": 9}
ALU_NAME = {v: k for k, v in ALU.items()}

IMM_I, IMM_S, IMM_B, IMM_J, IMM_U = 0, 1, 2, 3, 4
IMM_NAME = {0: "IMM_I", 1: "IMM_S", 2: "IMM_B", 3: "IMM_J", 4: "IMM_U"}

RESULT_ALU, RESULT_MEM, RESULT_PC4 = 0, 1, 2
RESULT_NAME = {0: "RESULT_ALU", 1: "RESULT_MEM", 2: "RESULT_PC4"}

SRCA_RF, SRCA_PC, SRCA_ZERO = 0, 1, 2
SRCA_NAME = {0: "SRCA_RF", 1: "SRCA_PC", 2: "SRCA_ZERO"}

FWD_RF, FWD_WB, FWD_MEM = 0, 1, 2
FWD_NAME = {0: "FWD_RF", 1: "FWD_WB", 2: "FWD_MEM"}

OP = {"RTYPE": 0b0110011, "IALU": 0b0010011, "LOAD": 0b0000011,
      "STORE": 0b0100011, "BRANCH": 0b1100011, "JAL": 0b1101111,
      "JALR": 0b1100111, "LUI": 0b0110111, "AUIPC": 0b0010111}
