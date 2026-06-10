"""
Helper utilities for safe WBF-TTA inference with Ultralytics YOLO models.
Place this file in the same folder as the notebook and use the example notebook cell below.
"""
import torch
from PIL import Image
import json

try:
    from ensemble_boxes import weighted_boxes_fusion
    WBF_AVAILABLE = True
except Exception:
    WBF_AVAILABLE = False


def safe_wbf_tta(model, image_list, imgsz=480, aug_passes=None, conf=0.25, iou=0.55, device=0, log_path=None):
    """Run WBF-TTA safely per-image to avoid CUDA OOM.

    - model: ultralytics.YOLO instance or path to weights
    - image_list: list of image file paths
    - imgsz: base image size
    - aug_passes: list of dicts with keys 'augment' and 'imgsz'
    - device: 0 (gpu 0) or 'cpu'
    - log_path: optional path to write a JSON lines log per image

    Returns: list of dicts {image, boxes:[{xyxy,conf,cls}], warnings:[]}
    """
    if aug_passes is None:
        aug_passes = [
            dict(augment=False, imgsz=imgsz),
            dict(augment=True,  imgsz=imgsz),
            dict(augment=False, imgsz=int(imgsz * 0.83)),
        ]

    results = []
    if log_path:
        log_f = open(log_path, 'w', encoding='utf-8')
    else:
        log_f = None

    for img_path in image_list:
        entry = {'image': img_path, 'boxes': [], 'warnings': []}
        boxes_list, scores_list, labels_list = [], [], []

        for ap in aug_passes:
            try:
                torch.cuda.empty_cache()
                out = model.predict(source=[img_path], conf=conf, iou=iou,
                                    device=device, save=False, verbose=False,
                                    augment=ap.get('augment', False), imgsz=ap.get('imgsz', imgsz))
            except RuntimeError as e:
                msg = str(e)
                entry['warnings'].append(f'predict error: {msg}')
                # try freeing memory and retry once on CPU with smaller size
                try:
                    torch.cuda.empty_cache()
                except Exception:
                    pass
                try:
                    out = model.predict(source=[img_path], conf=conf, iou=iou,
                                        device='cpu', save=False, verbose=False,
                                        augment=False, imgsz=min(384, imgsz))
                except Exception as e2:
                    entry['warnings'].append(f'retry failed: {e2}')
                    boxes_list.append([]); scores_list.append([]); labels_list.append([])
                    continue

            # extract boxes for this pass
            r = out[0]
            if getattr(r, 'boxes', None) and len(r.boxes):
                b = r.boxes.xyxy.cpu().numpy().copy()
                h, w = r.orig_shape
                # normalize to 0..1
                b[:, [0, 2]] /= w; b[:, [1, 3]] /= h
                boxes_list.append(b.tolist())
                scores_list.append(r.boxes.conf.cpu().numpy().tolist())
                labels_list.append(r.boxes.cls.cpu().numpy().astype(int).tolist())
            else:
                boxes_list.append([]); scores_list.append([]); labels_list.append([])

        # apply WBF if available and any detections exist
        if WBF_AVAILABLE and any(len(x) for x in boxes_list):
            try:
                fb, fs, fl = weighted_boxes_fusion(boxes_list, scores_list, labels_list,
                                                   iou_thr=0.55, skip_box_thr=0.05)
                # convert normalized to pixel xyxy
                img = Image.open(img_path)
                w, h = img.size
                for (x1, y1, x2, y2), s, c in zip(fb, fs, fl):
                    xyxy = [x1 * w, y1 * h, x2 * w, y2 * h]
                    entry['boxes'].append({'xyxy': [float(x) for x in xyxy], 'conf': float(s), 'cls': int(c)})
            except Exception as e:
                entry['warnings'].append(f'WBF failed: {e}')
        else:
            # fallback: take detections from first pass (if any)
            for i, bpass in enumerate(boxes_list):
                if bpass:
                    img = Image.open(img_path)
                    w, h = img.size
                    for (x1, y1, x2, y2), s, c in zip(bpass, scores_list[i], labels_list[i]):
                        entry['boxes'].append({'xyxy':[x1*w, y1*h, x2*w, y2*h], 'conf': float(s), 'cls': int(c)})
                    break

        results.append(entry)
        if log_f:
            log_f.write(json.dumps(entry, ensure_ascii=False) + '\n')
            log_f.flush()

    if log_f:
        log_f.close()
    return results


# Example notebook cell string (copy-paste into the notebook):
EXAMPLE_CELL = r"""
# Safe WBF-TTA (uses safe_wbf_tta helper module)
from safe_wbf_tta_helper import safe_wbf_tta

# sample list: reuse existing sample_wbf variable from the notebook or build one
sample = sample_wbf if 'sample_wbf' in globals() else sample[:min(50, len(sample))]

res = safe_wbf_tta(model_best, sample, imgsz=480, device=0, conf=0.25, iou=CFG.IOU_NMS,
                   aug_passes=None, log_path=f"{CFG.OUTPUT_DIR}/plots/wbf_tta_sample.jsonl")

print('WBF-TTA completed for', len(res), 'images')
print('Log saved to', f"{CFG.OUTPUT_DIR}/plots/wbf_tta_sample.jsonl")
"""
