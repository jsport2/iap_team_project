# CPU and CUDA on the same document

On 9 December 2026 we summarized [the library notice](../examples/library-notice.txt) with the News style on Windows, Python 3.12.16, Transformers 4.51.3 and the same pinned Kanana 1.5 2.1B Instruct weights. Both runs used greedy decoding with the same 384-token output budget. The short notice fit in one section on both devices.

| Metric | Ryzen 9 7945HX · FP32 | RTX 4070 Laptop · FP16 | Speedup |
|---|---:|---:|---:|
| Read file and load model | 9.123 s | 6.411 s | 1.42× |
| First request, including loading | 46.216 s | 8.555 s | 5.40× |
| Repeated request, median of three | 35.769 s | 1.678 s | 21.32× |

Repeated CPU runs took 34.223, 36.385 and 35.769 seconds. Repeated CUDA runs took 1.679, 1.674 and 1.678 seconds. GPU peak tensor allocation reported by PyTorch was 4,062 MiB. GPU driver 617.42, PyTorch 2.6.0+cu124; CPU baseline 2.6.0+cpu. The CPU environment was unchanged.

Timers start after importing PyTorch, with weights already on disk. They exclude process startup, model download and GUI rendering. CUDA timers synchronize the device before taking the measurement. The two environments used the application's normal precision for each device. Both returned the same text on all four runs. The summary retained the date, closing-time change and second-floor restriction but omitted the explicit p.m. qualifiers and the exam context. These results apply to this fixture and machine; longer documents and other GPUs will differ.

## Reproduce

Set `KANANA_MODEL_DIR` to the same complete snapshot in both environments. From the repository root, run these commands sequentially with the corresponding Python interpreter. Each command generates one first request and three repeated requests.

```text
python -m tools.benchmark --device cpu
python -m tools.benchmark --device cuda
```

The JSON reports include the actual device, precision, times, summary and SHA-256 of the input bytes. The benchmark fixture used here had digest `e3a3765e7e5474eda5d4c01cc94908491ceff805b02e4eb84e8175fe38e3dd44`. Line endings can change the byte digest between checkouts. Use the same local file for both devices.
