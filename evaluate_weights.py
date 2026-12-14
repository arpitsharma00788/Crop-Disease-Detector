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
print("\nv1 weight | Overall accuracy | Early blight accuracy")
for w in [1.0, 0.8, 0.7, 0.6, 0.5]:
    pred = (w * p1 + (1 - w) * p3).argmax(axis=1)
    acc = (pred == y_true).mean() * 100
    eb = (pred[y_true == EB] == EB).mean() * 100
    print("   %.1f    |     %.2f%%     |     %.1f%%" % (w, acc, eb)) 