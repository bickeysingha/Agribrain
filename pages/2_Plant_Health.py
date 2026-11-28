
import os
import requests
import streamlit as st
from dotenv import load_dotenv
from PIL import Image
from io import BytesIO

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="AgriBrain - Plant Health",
    page_icon="🌿",
    layout="wide"
)

# Navigation
if st.button("← Back to AgriBrain Dashboard", type="secondary"):
    st.switch_page("frontend_agri_brain.py")
    
st.markdown("---")

st.title("🌿 Plant Health Analysis")
st.write(
    "Upload or capture a sesame leaf image "
    "to analyse its condition using AgriBrain AI."
)

# API configuration
API_URL = os.getenv("AGRIBRAIN_API_URL")

if not API_URL:
    st.error("AgriBrain API configuration is missing.")
    st.stop()

PREDICT_URL = f"{API_URL.rstrip('/')}/predict"

# Image input
upload_col, camera_col = st.columns(2)

with upload_col:
    st.subheader("📁 Upload Leaf Photo")

    uploaded_image = st.file_uploader(
        "Choose a sesame leaf image",
        type=["jpg", "jpeg", "png"],
        key="sesame_upload"
    )

with camera_col:
    st.subheader("📷 Capture Leaf Photo")

    camera_image = st.camera_input(
        "Take a picture of a sesame leaf",
        key="sesame_camera"
    )

# Select image
selected_image = (
    uploaded_image
    if uploaded_image is not None
    else camera_image
)

if selected_image is not None:

    image_bytes = selected_image.getvalue()

    st.markdown("---")
    st.subheader("Selected Leaf Image")

    st.image(
        Image.open(BytesIO(image_bytes)),
        width=400
    )

    if st.button(
        "🔍 Analyse Leaf",
        type="primary",
        use_container_width=True
    ):

        try:
            with st.spinner("AgriBrain AI is analysing your leaf..."):

                upload_payload = {
                    "file": (
                        getattr(selected_image, "name", None) or "leaf.jpg",
                        image_bytes,
                        getattr(selected_image, "type", None) or "image/jpeg"
                    )
                }

                response = requests.post(
                    PREDICT_URL,
                    files=upload_payload,
                    timeout=180
                )

                response.raise_for_status()
                result = response.json()

            st.success("Leaf analysis completed!")

            st.markdown("---")
            st.subheader("🌱 Prediction Results")

            result_col1, result_col2 = st.columns(2)

            with result_col1:
                st.metric(
                    "Predicted Condition",
                    result["prediction"]
                )

            with result_col2:
                st.metric(
                    "Confidence",
                    f'{float(result["confidence"]) * 100:.2f}%'
                )

            st.write("**Confidence Status:**", result["status"])

            st.markdown("---")
            st.subheader("Top 3 Predictions")

            for item in result.get("predictions", []):
                st.write(
                    f'**{item["disease"]}** — '
                    f'{float(item["confidence"]) * 100:.2f}%'
                )

            st.info(
                "This is an AI-generated image classification result. "
                "Please verify the result through field inspection or "
                "an agricultural expert before taking treatment decisions."
            )

        except requests.exceptions.Timeout:
            st.error("The model server took too long to respond.")

        except requests.exceptions.HTTPError:
            st.error(f"API error: {response.status_code}")
            st.code(response.text[:3000])

        except requests.exceptions.RequestException as e:
            st.error(f"API connection error: {e}")

        except Exception as e:
            st.error(f"Analysis error: {e}")

else:
    st.info(
        "Upload a sesame leaf photo or capture one using your camera to begin."
    )
