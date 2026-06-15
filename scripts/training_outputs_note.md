# Training outputs & OOM note

Date: 2026-05-05

## Observed output (from notebook cell)

✓ ensemble-boxes ready
Running 3-pass WBF-TTA on 82 images...

Traceback (truncated):
OutOfMemoryError: CUDA out of memory. Tried to allocate 3.00 GiB (GPU 0; 15.89 GiB total capacity; 10.38 GiB already allocated; 1.54 GiB free; 13.93 GiB reserved in total by PyTorch) If reserved memory is >> allocated memory try setting max_split_size_mb to avoid fragmentation. See documentation for Memory Management and PYTORCH_CUDA_ALLOC_CONF


## Notebook training configuration (extracted from `yolov8-finetuning-for-ppe-detection.ipynb`)

- `BASE_MODEL`: yolo11x
- `WEIGHTS`: yolo11x.pt
- `CLASSES` (10): Hardhat, Mask, NO-Hardhat, NO-Mask, NO-Safety Vest, Person, Safety Cone, Safety Vest, machinery, vehicle
- `NUM_CLASSES`: 10
- `SEED`: 88
- `FRACTION`: 1.0
- `WORK_DIR`: /kaggle/working
- `OUTPUT_DIR`: /kaggle/working/OUTPUT

- Runtime / general:
  - `IMGSZ`: 512
  - `P1_IMGSZ`: 512
  - `P2_IMGSZ`: 640
  - `EVAL_IMGSZ`: 640
  - `BATCH`: -1 (auto)
  - `NBS`: 64
  - `WEIGHT_DECAY`: 5e-4
  - `IOU_NMS`: 0.65
  - `CONF_VAL`: 0.001
  - `CONF_VIS`: 0.40
  - `AMP`: True
  - `CACHE`: 'ram'
  - `WORKERS`: min(4, os.cpu_count())

- Two-phase schedule:
  - `TOTAL_EPOCH_BUDGET`: 100
  - `PHASE2_EPOCHS_BUDGET`: 25
  - `RUN_PHASE2`: True
  - Phase 1 (`P1_EPOCHS`): 75
  - Phase 2 (`P2_EPOCHS`): 25

- Loss / augmentation gains:
  - Phase 1: `P1_BOX`=7.5, `P1_CLS`=0.8, `P1_DFL`=1.5
    - Augs: `P1_MOSAIC`=1.0, `P1_COPY_PASTE`=0.1, `P1_MIXUP`=0.1, `P1_ERASING`=0.3
  - Phase 2: `P2_BOX`=12.0, `P2_CLS`=0.5, `P2_DFL`=2.0
    - Augs: `P2_MOSAIC`=0.0, `P2_COPY_PASTE`=0.0, `P2_MIXUP`=0.0, `P2_ERASING`=0.0

- Device usage in notebook:
  - Training/predict calls use `device=0` (GPU 0)


## OOM context & quick remedies

- OOM occurred during 3-pass WBF-TTA prediction on 82 images. PyTorch report: ~1.54 GiB free, 13.93 GiB reserved.

Short fixes to try (pick one or more):
- Reduce `imgsz` for TTA / predictions (use `imgsz=320` or lower).
- Run predictions in smaller batches or per-image (batch=1) instead of all 82 at once.
- Reduce number of TTA passes (use 1–2 passes) or skip high-res pass.
- Free GPU memory before predict: `torch.cuda.empty_cache()` and set `PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128`.
- Lower model precision / enable half (`half=True`) where supported for inference.
- Move to a larger GPU or run on CPU for prediction (slower).


## Next steps I can do for you

- If you want, I can:
  - add a small helper cell to the notebook that runs WBF-TTA with batch-size=1 and small imgsz and captures logs to `OUTPUT/plots/wbf_tta_sample.log`.
  - or extract and save full `phase1_train_console.log` / `phase2_train_console.log` if you run the notebook and provide paths or paste log tails here.

File saved in workspace as `training_outputs_note.md`.
