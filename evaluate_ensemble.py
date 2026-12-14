import numpy as np
import tensorflow as tf

DATA_DIR = "PlantVillage/train"
IMG_SIZE = (128, 128)
BATCH = 32

val_ds = tf.keras.utils.image_dataset_from_directory(
    DATA_DIR, validation_split=0.2, subset="validation",
    seed=42, image_size=IMG_SIZE, batch_size=BATCH)
class_names = val_ds.class_names
m1 = tf.keras.models.load_model("crop_model.keras")
m3 = tf.keras.models.load_model("crop_model_v3.keras")

y_true, p1, p3 = [], [], []
for x, y in val_ds:
    y_true.extend(y.numpy())
    p1.append(m1.predict(x, verbose=0))
    p3.append(m3.predict(x, verbose=0))
y_true = np.array(y_true)
p1, p3 = np.concatenate(p1), np.concatenate(p3)

EB = class_names.index("Tomato___Early_blight")


def show(name, probs):
    pred = probs.argmax(axis=1)
    acc = (pred == y_true).mean() * 100
    n = len(class_names)
    cm = np.zeros((n, n), dtype=int)
    for t, p in zip(y_true, pred):
        cm[t, p] += 1
    per = cm.diagonal() / cm.sum(axis=1).clip(min=1) * 100
    wrong = cm[EB].copy()
    wrong[EB] = 0
    j = wrong.argmax()
    print("\n=== %s ===" % name)
    print("Overall accuracy: %.2f%%" % acc)
    print("Tomato Early blight accuracy: %.1f%%" % per[EB])
    print("Early blight most often mistaken for: %s (%d images)" % (class_names[j], wrong[j]))
    print("Weakest 3 classes:")
    for i in np.argsort(per)[:3]:
        print("   %-50s %.1f%%" % (class_names[i], per[i]))


show("Model v1", p1)
show("Model v3", p3)
show("Ensemble (v1 + v3 average)", (p1 + p3) / 2) 