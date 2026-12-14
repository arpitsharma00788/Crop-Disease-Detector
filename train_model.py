import json
import tensorflow as tf
import matplotlib.pyplot as plt
from tensorflow.keras import layers, models

DATA_DIR = "PlantVillage/train"
IMG_SIZE = (128, 128)
BATCH = 32

# 1. Data load (80% training, 20% validation)
train_ds = tf.keras.utils.image_dataset_from_directory(
    DATA_DIR, validation_split=0.2, subset="training",
    seed=42, image_size=IMG_SIZE, batch_size=BATCH)

val_ds = tf.keras.utils.image_dataset_from_directory(
    DATA_DIR, validation_split=0.2, subset="validation",
    seed=42, image_size=IMG_SIZE, batch_size=BATCH)

class_names = train_ds.class_names
print("Total classes:", len(class_names))
print(class_names)

# Class names save (app me kaam aayenge)
with open("class_names.json", "w") as f:
    json.dump(class_names, f)

train_ds = train_ds.prefetch(tf.data.AUTOTUNE)
val_ds = val_ds.prefetch(tf.data.AUTOTUNE)

# 2. Model (MobileNetV2 + apni classification layer)
base = tf.keras.applications.MobileNetV2(
    input_shape=IMG_SIZE + (3,), include_top=False, weights="imagenet")
base.trainable = False

model = models.Sequential([
    layers.Input(shape=IMG_SIZE + (3,)),
    layers.Rescaling(1 / 127.5, offset=-1),
    base,
    layers.GlobalAveragePooling2D(),
    layers.Dropout(0.2),
    layers.Dense(len(class_names), activation="softmax"),
])

model.compile(optimizer="adam",
              loss="sparse_categorical_crossentropy",
              metrics=["accuracy"])

# 3. Training
history = model.fit(train_ds, validation_data=val_ds, epochs=5)

# 4. Save model
model.save("crop_model.keras")

# 5. Accuracy graph (report ke liye)
plt.plot(history.history["accuracy"], label="Train")
plt.plot(history.history["val_accuracy"], label="Validation")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()
plt.savefig("accuracy_graph.png")
print("Done! Model saved.")
