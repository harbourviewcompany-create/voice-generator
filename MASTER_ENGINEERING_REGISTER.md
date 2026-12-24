# VG10 engineering register

Status: initial draft; not certified.

Baseline inspected: README, browser entry point, Edge TTS CLI, Harbour profile. Existing CLI loads profile but does not use its values for synthesis. Preserve legacy paths.

## VG-001 Local neural baseline
Kokoro adapter, Willow target profile, PCM16 output validation, provenance receipt and unit tests. Existing stock voice is a benchmark only, not a certified original Willow identity. Model licensing, immutable weight revision, dependency lock, real inference and CPU/GPU benchmarks pending.

Run from repository root: `python -m pip install -r neural/requirements.txt` (system eSpeak NG may be required), `python -m unittest discover -s neural`, then `python -m neural.generate --text 'Hello there.' --output willow.wav`.

## Release gates
- Verify model and voice asset licensing and checkpoint digests before distribution.
- Compare independent engines on licensed corpus; certify Canadian accent and original speaker identity.
- Implement phoneme/prosody control, acoustic analysis, optimization and durable studio integration.
- Execute real inference, listening tests, latency/memory measurements and mobile certification.
- No paid infrastructure authorized; no deployment or merge performed.

## VG-001 runtime recovery
Run 51488954181 failed in spaCy curated transformers because torch.jit.script was unavailable. Pin compatible candidate runtime versions, explicitly install English linguistic model, check JIT availability and run acoustic tests with dependencies installed. Correction requires exact-head execution. No recording retrieved yet.

Run 51489859004: dependency installation succeeded; spaCy CLI failed importing click. Explicitly pin Click and Typer, install versioned English model wheel directly, run pip check and load model before synthesis. Pending verification.
