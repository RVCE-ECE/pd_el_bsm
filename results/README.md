# Simulation results

These results come from the final design in `src/` (1x1 tile, edge-triggered BYTE_STROBE and SAMPLE_COMMIT).

## 1_simulation_waveforms

| File | What it is |
|---|---|
| `tb.fst` | Waveform written by Icarus Verilog while running the cocotb test suite (`cd test && make`), the same command the GitHub **test** workflow runs. Open it in [Surfer](https://app.surfer-project.org) or GTKWave. |
| `results.xml` | Pass/fail record of the run: 11 of 11 tests passed. |
| `surfer_over_temperature_test.png` | Surfer screenshot of the over-temperature test: `uo_out` goes NORMAL → WARNING → CRITICAL with ISOLATE. |
| `surfer_thermal_prediction_test.png` | Surfer screenshot of the thermal ramp test: THERMAL_RISK (`uo_out[5]`) rises before ISOLATE (`uo_out[3]`). |
| `surfer_slow_host_test.png` | Surfer screenshot of the slow-host test: strobes held 25 clocks, each still counted once. |

`uo_out` bits, MSB first: CRITICAL, WARNING, THERMAL_RISK, SENSOR_DEGRADED, ISOLATE, DERATE, state[1:0]. `uio_out[7]` is BUSY.

In the thermal ramp test, voltage and current are perfectly constant, so the stuck-sensor check also sets SENSOR_DEGRADED (`uo_out[4]`). This comes from the original SV-PBS algorithm. Figure 3 repeats the ramp with small sensor noise.

## 2_figures

Plots drawn from the same simulation signals:

| File | Content |
|---|---|
| `fig1_sample_transfer.png` | One sample: six bytes with BYTE_STROBE, SAMPLE_COMMIT, then BUSY while the chip filters. |
| `fig2_over_temperature.png` | Over-temperature test: filtered temperature, state, DERATE, ISOLATE, WARNING, CRITICAL. |
| `fig3_thermal_prediction.png` | Temperature rising 0.5 °C per sample, with small noise on V and I: risk flagged 24 samples before isolation. |

## Regenerating

```sh
cd test && make FST= && cd ..                     # VCD waveform of the test suite (test/tb.fst, text VCD)
iverilog -g2012 -o fig.out $(ls src/*.v) results/scripts/tb_thermal_fig.v && vvp -n fig.out   # writes fig.vcd
python3 results/scripts/plot_waves.py test/tb.fst fig.vcd results/2_figures
```

`plot_waves.py` needs matplotlib.
