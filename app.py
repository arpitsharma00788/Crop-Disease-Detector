import json
import numpy as np
import streamlit as st
import tensorflow as tf
from PIL import Image

st.set_page_config(page_title="Crop Disease Detector", page_icon="🌱")

@st.cache_resource
def load_model():
    model = tf.keras.models.load_model("crop_model.keras")
    with open("class_names.json") as f:
        names = json.load(f)
    return model, names

model, class_names = load_model()

# Bimari ke hisaab se ilaaj ke tips
TIPS = {
    "healthy": "Fasal swasth hai. Niyamit paani aur khaad dete rahein.",
    "blight": "Bimar patte tod kar hata dein. Fungicide (jaise Mancozeb) ka chhidkav karein aur ek hi jagah baar-baar wahi fasal na ugayein.",
    "rust": "Fungicide spray karein, prabhavit patte hatayein aur patton par paani na rukne dein.",
    "mold": "Hawa ka aavagaman badhayein, nami kam karein aur fungicide ka upyog karein.",
    "spot": "Prabhavit patte nasht karein, upar se sinchai na karein aur copper-based fungicide use karein.",
    "mildew": "Hawa ka aavagaman badhayein aur sulphur-based fungicide spray karein.",
    "rot": "Prabhavit hisse hata dein, jal-nikasi theek rakhein aur fungicide lagayein.",
    "scab": "Girne wale patte jala dein aur fungicide ka samay par chhidkav karein.",
    "mite": "Neem oil ya miticide ka spray karein aur patton ke neeche check karein.",
    "virus": "Virus ka ilaaj nahi hota. Bimar paudhe ukhaad kar hata dein aur keede (whitefly/aphid) control karein.",
    "curl": "Bimar paudhe hata dein aur whitefly control karein (neem oil ya yellow sticky trap).",
}

def get_tip(label):
    low = label.lower()
    if "healthy" in low:
        return TIPS["healthy"]
    for key, tip in TIPS.items():
        if key in low:
            return tip
    return "Kripya kisi krishi visheshagya (agriculture expert) se salah lein."

st.title("🌱 Crop Disease Detector")
st.write("Patte ki photo upload karein, AI bimari pehchanega aur ilaaj batayega.")

file = st.file_uploader("Patte ki photo chunein", type=["jpg", "jpeg", "png"])

if file:
    img = Image.open(file).convert("RGB")
    st.image(img, caption="Upload ki hui photo", use_container_width=True)

    x = np.expand_dims(np.array(img.resize((128, 128)), dtype="float32"), 0)
    probs = model.predict(x)[0]
    idx = int(np.argmax(probs))
    label = class_names[idx].replace("___", " - ").replace("_", " ")
    confidence = float(probs[idx]) * 100

    st.subheader(f"Result: {label}")
    st.write(f"Confidence: **{confidence:.1f}%**")
    st.progress(min(int(confidence), 100))

    if "healthy" in label.lower():
        st.success(get_tip(label))
    else:
        st.warning("Ilaaj ke tips: " + get_tip(label))

    st.write("**Top 3 predictions:**")
    for i in np.argsort(probs)[::-1][:3]:
        st.write(f"- {class_names[i].replace('_', ' ')}: {probs[i] * 100:.1f}%")