import os
import numpy as np
import tensorflow as tf
from PIL import Image

DATA_DIR = "PlantVillage/train"
IMG_SIZE = (128, 128)
BATCH = 64

model = tf.keras.models.load_model("crop_model.keras")
lys = [l for l in model.layers if not isinstance(l, tf.keras.layers.InputLayer)]
rescale, base = lys[0], lys[1]


def feats(x):
    return tf.reduce_mean(base(rescale(x)), axis=(1, 2)).numpy()


def collect(subset, batches):
    ds = tf.keras.utils.image_dataset_from_directory(
        DATA_DIR, validation_split=0.2, subset=subset, seed=42,
        image_size=IMG_SIZE, batch_size=BATCH)
    out = []
    for i, (x, _) in enumerate(ds):
        if i >= batches:
            break
        out.append(feats(x))
    return np.concatenate(out)


print("Collecting features ...")
ftr = collect("training", 100)    # about 6400 training images
fva = collect("validation", 30)   # about 1900 validation images

mu = ftr.mean(axis=0)
cov = np.cov(ftr, rowvar=False) + 1e-3 * np.eye(ftr.shape[1])
prec = np.linalg.inv(cov).astype("float32")


def dist(f):
    d = f - mu
    return ((d @ prec) * d).sum(axis=1)


dv = dist(fva)
thr = float(np.percentile(dv, 99.5) * 1.3)
np.savez("ood.npz", mu=mu.astype("float32"), prec=prec, thr=thr)
print("\nDistance of normal leaf images: median %.0f, 99.5 percentile %.0f, max %.0f"
      % (np.median(dv), np.percentile(dv, 99.5), dv.max()))
print("Saved ood.npz with limit = %.0f" % thr)

# optional: put your own test photos in a folder named ood_test
if os.path.isdir("ood_test"):
    print("\nYour test images:")
    for name in sorted(os.listdir("ood_test")):
        try:
            img = Image.open(os.path.join("ood_test", name)).convert("RGB").resize(IMG_SIZE)
        except Exception:
            continue
        x = np.expand_dims(np.array(img, dtype="float32"), 0)
        d = dist(feats(x))[0]
        print("  %-30s distance %8.0f  ->  %s" % (name, d, "REJECT" if d > thr else "accept"))
        