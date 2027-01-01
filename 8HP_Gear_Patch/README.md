# 8HP gear detection patch – MS45.1 457LO02S

**Work in Progress.** Tested in an emulator only, never on an ECU or a transmission.

Port of [MagicOnioNn/ms45.1-4570LN00S-8hp-patch](https://github.com/MagicOnioNn/ms45.1-4570LN00S-8hp-patch) (MIT, commit 85224ea, written for 4570LN00S) to 457LO02S. The original license is included.

## What it does
- The DME recognises 7th and 8th gear on CAN message 0x0BA (raw codes 11 and 12).
- Reverse is handled internally as 10 instead of 7.
- Gear-dependent maps whose axis ends at 6th gear use the 6th gear value.

It does **not** add torque intervention, rev matching or any further message an 8HP needs.

## Requirements
- BN2000 operation: CAL `lc_var_bn2000` (0x4A25) = 1. The patch does not set it.
- **Not usable together with MS45X001**, which needs `lc_var_bn2000` = 0.
- Not compatible with the CAN11H/BN2000 hybrid patch.
- Only the internal MPC flash (448 kB) is changed.

Whether an 8HP really sends codes 11 and 12 has not been confirmed with a CAN log.

## Apply
Either apply the patch in TunerPro with `MS45.1_457LO02S_8HP_MPC.xdf`, or run

    python3 ms45_8hp_gear_patch.py MPC.bin MPC_8hp.bin [--remove]

Checksums and signature are corrected by the MS45 flasher.
