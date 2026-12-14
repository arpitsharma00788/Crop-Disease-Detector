import sys
import numpy as np
import tensorflow as tf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report, confusion_matrix

MODEL = sys.argv[1] if len(sys.argv) > 1 else "crop_model.keras"
TAG = MODEL.replace(".keras", "")
DATA_DIR = "PlantVillage/train"
IMG_SIZE = (128, 128)
BATCH = 32

# same split as training (seed=42), so validation images are never seen in training
val_ds = tf.keras.utils.image_dataset_from_directory(
    DATA_DIR, validation_split=0.2, subset="validation",
    seed=42, image_size=IMG_SIZE, batch_size=BATCH)
class_names = val_ds.class_names
model = tf.keras.models.load_model(MODEL)

y_true, y_pred = [], []
for x, y in val_ds:
    p = model.predict(x, verbose=0)
    y_true.extend(y.numpy())
    y_pred.extend(np.argmax(p, axis=1))
y_true, y_pred = np.array(y_true), np.array(y_pred)

acc = (y_true == y_pred).mean() * 100
print("\nModel:", MODEL)
print("Validation images:", len(y_true))
print("Overall accuracy: %.2f%%" % acc)

report = classification_report(y_true, y_pred, target_names=class_names, digits=3)
index_list = "\n".join("%d = %s" % (i, n) for i, n in enumerate(class_names))
with open(TAG + "_report.txt", "w", encoding="utf-8") as f:
    f.write("Overall accuracy: %.2f%%\n\n%s\n\nClass index:\n%s\n" % (acc, report, index_list))

# per-class accuracy, weakest classes
cm = confusion_matrix(y_true, y_pred)
per_class = cm.diagonal() / cm.sum(axis=1).clip(min=1) * 100
worst = np.argsort(per_class)[:5]
print("\nWeakest 5 classes:")
for i in worst:
    print("  %-55s %.1f%%" % (class_names[i], per_class[i]))

# confusion matrix picture
fig, ax = plt.subplots(figsize=(13, 11))
im = ax.imshow(cm, cmap="Greens")
ax.set_title("Confusion Matrix (%s) - accuracy %.2f%%" % (MODEL, acc))
ax.set_xlabel("Predicted class number")
ax.set_ylabel("True class number")
ax.set_xticks(range(len(class_names)))
ax.set_yticks(range(len(class_names)))
ax.tick_params(labelsize=7)
fig.colorbar(im)
plt.savefig(TAG + "_confusion.png", dpi=150, bbox_inches="tight")
print("\nSaved:", TAG + "_report.txt", "and", TAG + "_confusion.png")
