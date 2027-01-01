# MS45X

MS45X001 is a custom software for the BMW Siemens **MS45.1** engine control unit, based on **457LO02S**. All extensions are built into one program and are switched on in the tune file. Nothing has to be patched separately.

Inspired by [MS4x.net](https://www.ms4x.net).

> **Beta.** Everything listed here has only been checked statically, in a PowerPC emulator or in simulation. **Nothing has been tested on an ECU, on a bench or in a vehicle.**

## Disclaimer

For off-road, motorsport and closed-course use only. Several features (ignition cut, lambda sensor variants, anti-lag, boost control) are not road legal and can destroy the catalytic converter, turbocharger or engine. A wrong flash can brick the ECU; recovery may require BDM. Use at your own risk. Not affiliated with BMW or Siemens.

## Overview

| | |
|---|---|
| ECU | Siemens MS45.1 (MPC555) |
| Base software | 457LO02S |
| Version | MS45X001 |
| Variants | Standard and Extended |
| Definitions | TunerPro XDF and ADX (author: Daniel_F.) |
| Status | Beta, emulator only |

## Standard or Extended

| Variant | Use |
|---|---|
| Standard | Stock load range, naturally aspirated, also with a MAP sensor instead of the air mass meter |
| Extended | Extended load limit (load values at half resolution). Required for the RS4 HFM, boost controller and MAP sensor monitoring |

Each variant has one program for all engine versions; the tune file has to match your current data version.

**Program and tune belong together** (identifier `MS45X1S2` / `E2`). Always flash both.

## Features

All switches are in the XDF category **00 START HERE**. As delivered they are off, except the load sensor fault cut.

| Feature | Switch | Standard | Extended | Default |
|---|---|---|---|---|
| [Load source](#load-source) | `c_conf_load` | ✔ | ✔ | stock HFM |
| [Measured load for boost](#measured-load-for-boost) | `c_map_inj_conf`, `c_hfm_inj_conf` | – | ✔ | off |
| [Fuel pressure correction](#fuel-pressure-correction) | `c_prs_map_conf` | – | ✔ | off |
| [RS4 HFM](#rs4-hfm) | `c_hfm_type` | – | ✔ | off |
| [Boost controller](#boost-controller) | `c_conf_bc` | – | ✔ | off |
| [MAP sensor monitoring](#map-sensor-monitoring) | `c_conf_mon` | – | ✔ | off |
| [Load sensor fault cut](#load-sensor-fault-cut) | `c_flt_cut_conf` | – | ✔ | **on** |
| [Flex fuel](#flex-fuel) | `c_conf_ff` | ✔ | ✔ | off |
| [LPG](#lpg) | `c_conf_lpg` | ✔ | ✔ | off |
| [Rev matching](#rev-matching) | `c_conf_zg` | ✔ | ✔ | off |
| [Ignition cut](#ignition-cut) | `c_igl_mode`, `c_igc_mode` | ✔ | ✔ | off |
| [Launch control / NLS / RAL](#launch-control-no-lift-shift-rolling-anti-lag) | `c_conf_lc`, `c_conf_nls`, `c_conf_ral` | ✔ | ✔ | off |
| [Idle actuator delete](#idle-actuator-delete) | `c_isa_off` | ✔ | ✔ | off |
| [Lambda sensor variants](#lambda-sensor-variants) | `c_conf_cat` | ✔ | ✔ | stock |
| [MIL knock light](#mil-knock-light) | `lv_mil_knk_lv_1`, `lv_mil_knk_lv_2` | ✔ | ✔ | off |
| [M3 cluster LEDs](#m3-cluster-leds) | `lv_icl_toil_led`, `lv_icl_n_led` | ✔ | ✔ | off |

## Feature Details

### Load Source
- HFM (stock), MAP sensor on X60004-15, or Alpha-N without both
- MAP sensor scaling with `c_map_gain` / `c_map_ofs`; the 5 V supply on the MS45.1 is unconfirmed, measure first
- Clear the fault memory after changing the load source

### Measured Load for Boost
- Injection load taken from the measured MAP sensor or air mass meter value, with optional prediction
- Mandatory for boost

### Fuel Pressure Correction
- Uses the measured MAP sensor value for the pressure difference across the injectors (only if it is higher than the model value)
- Enable only with a fuel pressure regulator referenced to atmosphere, never with a boost referenced one
- `ip_fac_ti_prs` is extended to low pressure differences (square root law, calculated, not measured); in the stock range the factor differs by less than 0.06 %, also with the switch off
- If the MAP sensor fails under boost, the model value is used again and the mixture runs lean

### RS4 HFM
- Separate characteristic for the Bosch 0280218067 up to 2048 kg/h; the stock characteristic stays unchanged
- Only enable it if this sensor is fitted, otherwise the load is completely wrong

### Boost Controller
- PWM output on the tank vent valve driver, pre-control or closed loop
- Learning starts only after the setpoint has been reached once (`c_bc_i_thr`, default about 20 kPa); do not set the pre-control too high
- If learned values are already stored in the EEPROM, increment `c_bc_ad_id`
- Ignition, lambda, torque model, boost and monitoring maps have to be calibrated for the engine first

### MAP Sensor Monitoring
- Off, observe only, or react
- Limit values have to be adapted to the engine before use

### Load Sensor Fault Cut
- Fuel cut when the sensor used for the measured load fails
- Never switch it off with boost

### Flex Fuel
- Ethanol sensor evaluation with fuel correction and enrichment
- Sensor type selectable with `c_conf_ff` (same address, existing tunes keep working): 0 = off, 1 = 0–5 V sensor on the ADC input `c_ff_ch`, 2 = 50–150 Hz frequency sensor on X60003-19. A change takes effect after switching the ignition off and on
- With `c_conf_ff` = 2 the BSD communication of generator and oil level sensor is switched off, because X60003-19 is the BSD pin
- **Do not connect a frequency sensor before the input circuit has been measured.** This mode has only been tested in an emulator with a hand-made TPU model
- Ignition angle blended between the petrol maps and E100 maps (`ip_iga_bas_e100`, `ip_iga_ref_e100`), sub-switch `c_ff_iga_conf` (delivered as 1, acts only with flex fuel on)
- The E100 maps are calculated starting values (at most +3° over RON98), **not tested on an engine**: calibrate on a dyno with knock monitoring
- VANOS and boost are not interpolated; check injector and pump capacity

### LPG
- Separate fuel adaptations for petrol and LPG, knock adaptation frozen on LPG
- Own ignition maps and VANOS full load and part load maps, sub-switches `c_lpg_iga_conf` / `c_lpg_cam_conf` (delivered as 1, act only with LPG on)
- **The LPG maps are copies of the petrol values, not LPG values**: calibrate on a dyno before use
- While the LPG signal is active, the LPG maps take priority over flex fuel
- The input for the LPG flag has to be determined first (`c_lpg_port_idx` / `c_lpg_port_mask`) with the two scripts in `MS45X001/Build/tools/`, not confirmed in a vehicle

### Rev Matching
- Throttle blip when downshifting, manual gearbox only; triggered by clutch with brake or a short pedal tap
- `c_conf_zg`: 1 = on, 2 = only with the cruise control main switch on
- 5-speed and 6-speed: the gear is detected from engine speed / vehicle speed using `c_zg_ratio_1..6` (window `c_zg_tol`, default 8 %). No matching gear, no blip
- Set `c_zg_ratio_6` = 0 for a 5-speed gearbox
- The target speed follows the vehicle speed every 10 ms during the blip (hard braking), using the fine wheel pulse signal (1/128 km/h); the change per step is limited so that a locking wheel does not make it jump
- The default ratios are estimates: log first and enter your own values until `zg_gear` is correct in every gear

### Ignition Cut
- At the rev limiter (`c_igl_mode`) and instead of fuel cut for AMT shifts (`c_igc_mode`)
- Unburnt fuel damages the catalytic converter

### Launch Control, No-Lift Shift, Rolling Anti-Lag
- Manual gearbox only
- Limiter type per function: stock limiter, own fuel cut, or ignition cut
- Lambda target and ignition retard per function, optionally blended by ethanol content (`c_e85_on`, needs flex fuel)
- While active, misfire and ignition monitoring and lambda control are off; knock control and torque monitoring stay active
- With `c_igl_mode` = 1 the stock limiter type is blocked

### Idle Actuator Delete
- Idle air only through the throttle, with replacement starting maps
- The starting values come from a single engine, check cold start

### Lambda Sensor Variants
| `c_conf_cat` | Setup |
|---|---|
| 0–2 | stock |
| 3 | 1 pre-cat sensor |
| 4 | 1 pre-cat + 1 post-cat |
| 5 | Y pipe: 2 pre-cat + 1 post-cat |

Do not change the stock value of your tune unless the exhaust system was modified.

### MIL Knock Light
- The check engine light indicates detected knock

### M3 Cluster LEDs
- Oil temperature warm-up LEDs and shift lights on the E46 M3 instrument cluster

## 8HP Gear Detection (separate patch)

[`8HP_Gear_Patch/`](8HP_Gear_Patch/) lets the DME recognise 7th and 8th gear of a ZF 8HP on BN2000. It is **not** part of MS45X001 and cannot be combined with it, because it needs `lc_var_bn2000` = 1. Emulator tested only.

## Safety Guard

If the tune does not match the program, or the switches form a forbidden combination, injection is cut above 1500 rpm. The same applies with `lc_var_bn2000` = 1.

Limits of the guard:

- **A stock program with an Extended tune cannot be caught.** All load values are then scaled wrongly.
- Map values (ignition, lambda, boost targets, torque model) are not checked.

`Tune_Tester.html` checks a tune file in the browser before flashing. Do not flash if it shows red.

## Logging

| File | Content |
|---|---|
| `Standard/…_Log.adx`, `Extended/…_Log.adx` | General logging for each variant |
| `MS45X001_Status.adx` | Guard status `cfg_status`, must be 0 |
| `MS45.1_457LO02S_LCNLS.adx` | Launch control, NLS, rolling anti-lag |
| `MS45.1_457LO02S_Rev_Matching.adx` | Rev matching |
| `Extended/MS45.1_457LO02S_BOOST_PID_Log.adx` | Boost controller tuning (preferred) |

### MS45X Logger (browser)

[MS45X Logger](https://danielf1978.github.io/MS45X/MS45X001/MS45X_Logger.html) logs live in the browser over a K+DCAN cable, without TunerPro. It needs Chrome or Edge on a computer (Web Serial); no installation.

- Built-in profiles: Standard, Extended and Boost PID (copies of the ADX files above); your own ADX can be loaded
- "CID" profile with a free selection of up to 42 values, independent of the program version
- Live tiles, up to 6 traces (30 s), value list, CSV export, simulator without a car
- German / English user interface, switchable in the header
- RAM address tables for MS45.1 457LL01S, LL30S, LM00S, LM01S, LN00S, LO02S and MS45.0 456BK01S, BL01S, BL30S, BM00S, BN00S, BO02S. Addresses for versions other than 457LO02S were transferred by code comparison; values that are missing are greyed out
- MS45.0 has narrowband sensors only: the pre-cat sensor voltage is shown instead of actual lambda
- Idea and first channel selection: a community member's MS45 terminal logger

> **Beta:** tested against an emulated ECU only, **not in a vehicle**. The real sample rate is unknown.

## Installation

1. Back up your program and tune.
2. Build the files from your own stock 457LO02S MPC (448 kB) and external flash (1 MB), either way gives the same result:
    - **Browser (no Python):** open the [Patcher](https://danielf1978.github.io/MS45X/MS45X001/Patcher.html) (or download `MS45X001/Patcher.html` and open it locally), select your files, download the ZIP. Your files stay on your computer; an internet connection is needed to load the Python runtime (Pyodide).
    - **Command line:** `python3 Build/ms45x001_build.py MPC.bin FLASH.bin OUTPUT_FOLDER [TUNE.bin ...]`, where `TUNE.bin` is an optional stock 116 kB tune.
3. Open the tune in TunerPro with the matching XDF and enable functions under **00 START HERE**.
4. Drop the tune into the [Tune Tester](https://danielf1978.github.io/MS45X/MS45X001/Tune_Tester.html).
5. Full flash the program, **then flash the tune**. Only then start the engine. The full flash does not write the tune.
6. Check `cfg_status` = 0.

To return to stock, flash the stock program and the stock tune.

## Repository Layout

```
MS45X/
├── MS45X001/
│   ├── Standard/         XDF and logging ADX
│   ├── Extended/         XDF and logging ADX
│   ├── Build/            build script, patch modules, sources, tools
│   ├── Patcher.html      build the files in the browser
│   ├── MS45X_Checksum_Corrector.html  check and correct monitor sums and CRCs
│   ├── Tune_Tester.html
│   ├── MS45X_Logger.html  live logger in the browser
│   ├── SHA256SUMS.txt    checksums of the built package
│   └── *.adx             status, launch control and rev matching logging
├── LICENSE
└── README.md
```

No BMW firmware or calibration files are included.

## License

[PolyForm Noncommercial 1.0.0](LICENSE): free for noncommercial use, including private and hobby use; commercial use is not permitted by this license. BMW and Siemens software and data, and third-party material, are not covered.

## Monitor checksums
Besides CRC and signature, the torque monitor has two 64-bit sums (code sum in flash, calibration sum in the tune).
The flasher does not correct them. The build script and Patcher set both. **Do not flash files built before the update of 2026-12-26, 21:58 CET. Rebuild them with the current Patcher.**
[MS45X Checksum Corrector](https://danielf1978.github.io/MS45X/MS45X001/MS45X_Checksum_Corrector.html) checks and corrects both sums and the calibration/program CRCs in the browser (tune alone, or flash together with MPC). It does not sign; the flasher still sets the signature.
Tune Tester also checks the calibration sum of a tune.
After TunerPro changes in CAL 0x240-0x7C8 (mainly `*_mon` parameters), check the tune with Tune Tester.
After XDF patches, check flash and MPC with the MS45X Checksum Corrector before flashing. Checked in an emulator only.
