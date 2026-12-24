# Vendored Python code

## applio

The part of [Applio](https://github.com/IAHispano/Applio) (MIT, see `applio/LICENSE`) that trains RVC voices and converts
with them, at commit `6d5d9511b7e719b1f613362bc767e841ad72fa72`. Setup copies it to `<runtime>/applio`, where its
environment and models also are.

Left out: the web interface (`app.py`, `tabs`, the rest of `assets`), live conversion (`rvc/realtime`, except
`onnx_decoder.py`), its text to speech, the installers, and the reference recordings Mimvox does not use.

Our changes to it:

- **Intel GPUs (XPU).** Applio picks CUDA, MPS or the CPU itself. `xpu_available` in `rvc/configs/config.py` adds XPU,
  and extraction, training and conversion use it. `MIMVOX_RVC_DEVICE=cpu` keeps them on the CPU.
- **`channels_last_input` in `rvc/train/train.py`.** On XPU the discriminator's 2D convolutions run in the channels-last
  memory layout: in the default one oneDNN fails on the backward pass with "could not create a primitive".
- **Faster training on XPU.** Mixed precision (bf16) and the fused AdamW; `keep_fused` keeps it when a checkpoint comes
  from another device. The last stage of the generator (`hifigan_nsf.py`) stays in fp32: in bf16 its rounding is heard as
  noise, and the mel loss was 24.7 instead of 18.6. `losses.py` sums in fp32, and `grad_norm` in `commons.py` works on
  all gradients at once. With fp32 and fp16 the generator gives the same output as before.
- **The App Store sandbox.** With `APP_SANDBOX_CONTAINER_ID` set, `rvc/train/train.py` loads its data without worker
  processes, whose shared memory the sandbox refuses, and `rvc/lib/tools/inspect_checkpoint.py` and
  `rvc/train/process/model_information.py` load weights only, never a pickle that may run code.

To take a newer commit, copy the same files from it, make these changes again, and set `APPLIO_COMMIT` in
`tools/setup/setup.py`.
