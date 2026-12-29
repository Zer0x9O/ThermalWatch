# RTX 4090 gaming baseline

**December 28, 2026 · Windows · NVIDIA-SMI · Desktop**

**Game:** COD MW4 (as reported). The player reported no crashes, freezes or graphical artifacts.

The confirmed setting for `PCIEX16(G5)_1 Link Speed` was Gen 3. The original CSV filename reflects an earlier assumption. The Gen 1 samples reflect the link speed at those moments. Use Gen 3 ×8 as the observed sustained gaming baseline.

## Capture quality

The file covers 17:41:53.426 through 17:57:34.810 on the recording computer. All 470 samples contain every requested field. Intervals range from 2.000 to 2.017 seconds. Events between samples can go undetected.

| PCIe generation | Samples | Width |
| --- | ---: | --- |
| Gen 1 | 30 | ×8 |
| Gen 2 | 3 | ×8 |
| Gen 3 | 437 | ×8 |

The driver reported a maximum of Gen 3 ×16 throughout. The longest consecutive Gen 3 interval ran from 17:42:41.620 through 17:57:10.707. This interval is a proxy for the workload. Game start and stop markers were unavailable.

| Metric during the 434-sample interval | Mean | Peak |
| --- | ---: | ---: |
| GPU temperature | 45.50°C | 52.45°C |
| GPU utilization | 69.04% | 90% |
| GPU power draw | 169.82 W | 225.93 W |

The temperature and power peaks coincided at 17:56:22.533. At that sample, utilization was 85% and the graphics clock was 2,745 MHz. The final sample showed 38.16°C at Gen 1 ×8.

## Interpretation and next checks

The observed GPU temperature provides no clear evidence of core overheating during this run. The file lacks GPU hottest-point and memory temperatures, thermal slowdown flags, PCIe replay counters and Windows hardware events. No conclusion about a prior freeze follows from this run alone.

### Why the link may remain at ×8

An earlier BIOS photo shows Gen 4 selected, with `PCIEX16(G5)_1` at ×8 and both `M.2_1` and `M.2_2` at ×4. The player confirmed the later change to Gen 3 and two installed SSDs. The [ASUS ROG Maximus Z790 Dark Hero specifications](https://rog.asus.com/motherboards/rog-maximus/rog-maximus-z790-dark-hero/spec/) state that enabling `M.2_1` limits the primary GPU slot to ×8. With that slot assignment unchanged, the observed width is expected even though the driver lists ×16 as the maximum.

Keep the configuration unchanged for comparable runs. Record the time of any symptoms alongside thermal and hardware event data. This NVIDIA-SMI capture is separate from ThermalWatch provider tests.

## How this capture informs the design

[ADR 0001](decisions/0001-nvidia-sensor-access.md) explains the role of NVIDIA-SMI as a reference. This CSV came from that utility. The [local dashboard](decisions/0006-local-dashboard.md) keeps only the latest sample and cannot reconstruct this session.
