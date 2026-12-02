# ============================================================
# AI FOOD NUTRITION & SHELF-LIFE ANALYZER
# ============================================================

from dotenv import load_dotenv
load_dotenv()

import os
import re
import streamlit as st
import google.generativeai as genai
from PIL import Image


# ============================================================
# GEMINI CONFIGURATION
# ============================================================

try:
    API_KEY = st.secrets["GOOGLE_API_KEY"]
except (KeyError, FileNotFoundError):
    API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    st.error("GOOGLE_API_KEY was not found. Please check your .env file.")
    st.stop()

genai.configure(api_key=API_KEY)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="AI Food & Shelf-Life Analyzer",
    page_icon="🍎",
    layout="wide"
)


# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown("""
<style>

.main-title {
    text-align: center;
    font-size: 42px;
    font-weight: 700;
    margin-bottom: 5px;
}

.subtitle {
    text-align: center;
    font-size: 18px;
    margin-bottom: 30px;
}

.info-card {
    padding: 20px;
    border-radius: 12px;
    border: 1px solid rgba(128,128,128,0.25);
    text-align: center;
    margin-bottom: 15px;
}

.info-title {
    font-size: 15px;
    font-weight: 600;
}

.info-value {
    font-size: 25px;
    font-weight: 700;
    margin-top: 8px;
}

.section-title {
    font-size: 25px;
    font-weight: 700;
    margin-top: 20px;
    margin-bottom: 10px;
}

.warning-box {
    padding: 18px;
    border-radius: 10px;
    border: 1px solid rgba(200, 150, 0, 0.5);
    margin-top: 15px;
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<div class="main-title">🍎 AI Food & Shelf-Life Analyzer</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">AI-powered nutrition analysis and estimated food shelf life</div>',
    unsafe_allow_html=True
)


# ============================================================
# GEMINI FUNCTION
# ============================================================

@st.cache_data
def get_gemini_response(user_input, image_data, prompt):

    model = genai.GenerativeModel("gemini-3.6-flash")

    response = model.generate_content(
        [user_input, image_data[0], prompt]
    )

    return response.text


# ============================================================
# IMAGE PROCESSING
# ============================================================

def input_image_setup(uploaded_file):

    if uploaded_file is not None:

        bytes_data = uploaded_file.getvalue()

        image_parts = [
            {
                "mime_type": uploaded_file.type,
                "data": bytes_data
            }
        ]

        return image_parts

    raise FileNotFoundError("No file uploaded")


# ============================================================
# USER INPUT SECTION
# ============================================================

st.markdown(
    '<div class="section-title">📷 Upload Food</div>',
    unsafe_allow_html=True
)

uploaded_file = st.file_uploader(
    "Choose a food image",
    type=["jpg", "jpeg", "png"]
)


# ============================================================
# IMAGE PREVIEW
# ============================================================

if uploaded_file is not None:

    image = Image.open(uploaded_file)

    st.image(
        image,
        caption="Uploaded Food Image",
        width="stretch"
    )


# ============================================================
# ADDITIONAL INFORMATION
# ============================================================

st.markdown(
    '<div class="section-title">📝 Food Information</div>',
    unsafe_allow_html=True
)

col1, col2, col3 = st.columns(3)

with col1:

    food_description = st.text_input(
        "Food description (optional)",
        placeholder="Example: cooked rice"
    )

with col2:

    storage_condition = st.selectbox(
        "Storage condition",
        [
            "Refrigerator",
            "Room Temperature",
            "Freezer",
            "Not Sure"
        ]
    )

with col3:

    opened = st.selectbox(
        "Already opened/prepared?",
        [
            "Not specified",
            "Yes",
            "No"
        ]
    )


prepared_date = st.date_input(
    "Date prepared/purchased (optional)"
)


# ============================================================
# ANALYSIS PROMPT
# ============================================================

input_prompt = f"""
You are an expert nutritionist and food-storage assistant.

Analyze the food visible in the uploaded image.

User information:
Food description: {food_description}
Storage condition: {storage_condition}
Already opened/prepared: {opened}
Date prepared/purchased: {prepared_date}

Return a concise but useful analysis.

IMPORTANT:
Shelf life is only an ESTIMATE.
Do not claim that the food is definitely safe for a specific number of days.
An image cannot determine exact preparation time, contamination,
storage history or temperature history.

For the food shown, provide:

FOOD_NAME:
<food name>

CALORIES:
<number>

PORTION:
<estimated portion>

CARBS:
<number> g

PROTEIN:
<number> g

FAT:
<number> g

CATEGORY:
<fruit / vegetable / grain / dairy / meat / seafood / snack / other>

ESTIMATED_SHELF_LIFE:
<approximate duration>

SHELF_LIFE_STATUS:
<Use Soon / Short Shelf Life / Longer Shelf Life / Unable to Determine>

STORAGE_RECOMMENDATION:
<short practical recommendation>

SPOILAGE_SIGNS:
<important signs to check>

SHELF_LIFE_CONFIDENCE:
<number from 0 to 100>

OVERALL_CONFIDENCE:
<number from 0 to 100>

HEALTH_NOTE:
<short nutrition or food-safety note>

If the food cannot be confidently identified, clearly say so.

Keep the response concise.
"""


# ============================================================
# ANALYZE BUTTON
# ============================================================

analyze_button = st.button(
    "🔍 Analyze Food",
    type="primary",
    use_container_width=True
)


# ============================================================
# ANALYSIS
# ============================================================

if analyze_button:

    if uploaded_file is None:

        st.warning("⚠️ Please upload a food image first.")

    else:

        with st.spinner(
            "🤖 Gemini is analyzing your food..."
        ):

            try:

                image_data = input_image_setup(uploaded_file)

                response = get_gemini_response(
                    food_description,
                    image_data,
                    input_prompt
                )

                # Store response for display/download
                st.session_state["analysis_response"] = response

            except Exception as e:

                st.error("❌ An error occurred while analyzing the image.")
                st.exception(e)


# ============================================================
# DISPLAY RESULT
# ============================================================

if "analysis_response" in st.session_state:

    response = st.session_state["analysis_response"]

    st.divider()

    st.markdown(
        '<div class="section-title">📊 Analysis Results</div>',
        unsafe_allow_html=True
    )

    # --------------------------------------------------------
    # Extract basic values from Gemini response
    # --------------------------------------------------------

    def extract_value(label, text):

        pattern = rf"{label}\s*:\s*(.+)"

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

        return "Not available"


    food_name = extract_value(
        "FOOD_NAME",
        response
    )

    calories = extract_value(
        "CALORIES",
        response
    )

    portion = extract_value(
        "PORTION",
        response
    )

    carbs = extract_value(
        "CARBS",
        response
    )

    protein = extract_value(
        "PROTEIN",
        response
    )

    fat = extract_value(
        "FAT",
        response
    )

    shelf_life = extract_value(
        "ESTIMATED_SHELF_LIFE",
        response
    )

    shelf_status = extract_value(
        "SHELF_LIFE_STATUS",
        response
    )

    shelf_confidence = extract_value(
        "SHELF_LIFE_CONFIDENCE",
        response
    )

    overall_confidence = extract_value(
        "OVERALL_CONFIDENCE",
        response
    )


    # --------------------------------------------------------
    # Food name
    # --------------------------------------------------------

    st.subheader("🍽️ Food Identified")

    st.write(
        f"### {food_name}"
    )


    # --------------------------------------------------------
    # Main information cards
    # --------------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.markdown(
            f"""
            <div class="info-card">
                <div class="info-title">🔥 Calories</div>
                <div class="info-value">{calories}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:

        st.markdown(
            f"""
            <div class="info-card">
                <div class="info-title">📅 Estimated Shelf Life</div>
                <div class="info-value">{shelf_life}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col3:

        st.markdown(
            f"""
            <div class="info-card">
                <div class="info-title">⏳ Shelf Status</div>
                <div class="info-value">{shelf_status}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col4:

        st.markdown(
            f"""
            <div class="info-card">
                <div class="info-title">🎯 Confidence</div>
                <div class="info-value">{overall_confidence}</div>
            </div>
            """,
            unsafe_allow_html=True
        )


    # --------------------------------------------------------
    # Nutrition
    # --------------------------------------------------------

    st.subheader("🥗 Nutritional Information")

    nutrition_col1, nutrition_col2, nutrition_col3 = st.columns(3)

    with nutrition_col1:
        st.metric(
            "Carbohydrates",
            carbs
        )

    with nutrition_col2:
        st.metric(
            "Protein",
            protein
        )

    with nutrition_col3:
        st.metric(
            "Fat",
            fat
        )


    st.write(
        f"**Estimated Portion:** {portion}"
    )


    # --------------------------------------------------------
    # Shelf-life information
    # --------------------------------------------------------

    st.subheader("📅 Shelf-Life Information")

    shelf_col1, shelf_col2 = st.columns(2)

    with shelf_col1:

        st.info(
            f"**Estimated Shelf Life:** {shelf_life}"
        )

        st.write(
            f"**Shelf-Life Confidence:** {shelf_confidence}"
        )

    with shelf_col2:

        storage_advice = extract_value(
            "STORAGE_RECOMMENDATION",
            response
        )

        st.success(
            f"❄️ **Recommended Storage**\n\n{storage_advice}"
        )


    # --------------------------------------------------------
    # Spoilage signs
    # --------------------------------------------------------

    st.subheader("⚠️ Signs of Spoilage")

    spoilage = extract_value(
        "SPOILAGE_SIGNS",
        response
    )

    st.warning(spoilage)


    # --------------------------------------------------------
    # Health note
    # --------------------------------------------------------

    st.subheader("💡 Health & Safety Note")

    health_note = extract_value(
        "HEALTH_NOTE",
        response
    )

    st.write(health_note)


    # --------------------------------------------------------
    # Full AI response
    # --------------------------------------------------------

    with st.expander("🔎 View Full AI Analysis"):

        st.write(response)


    # --------------------------------------------------------
    # Download report
    # --------------------------------------------------------

    report = f"""
AI FOOD & SHELF-LIFE ANALYSIS
================================

Food:
{food_name}

Calories:
{calories}

Portion:
{portion}

Carbohydrates:
{carbs}

Protein:
{protein}

Fat:
{fat}

Estimated Shelf Life:
{shelf_life}

Shelf-Life Status:
{shelf_status}

Shelf-Life Confidence:
{shelf_confidence}

Overall Confidence:
{overall_confidence}

Storage Recommendation:
{extract_value("STORAGE_RECOMMENDATION", response)}

Signs of Spoilage:
{spoilage}

Health Note:
{health_note}

================================
IMPORTANT DISCLAIMER

Shelf-life information generated by this application is an AI-based estimate.
It is not a guarantee of food safety. Actual shelf life depends on food
condition, preparation, packaging, storage temperature, contamination,
and other factors.

When in doubt about whether food is safe to eat, follow appropriate
food-safety guidance and discard questionable food.
"""

    st.download_button(
        label="📥 Download Analysis Report",
        data=report,
        file_name="food_analysis_report.txt",
        mime="text/plain"
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "🤖 Powered by Google Gemini | "
    "AI-generated nutrition and shelf-life estimates"
)

st.caption(
    "⚠️ Shelf-life estimates are informational only and are not a guarantee "
    "of food safety."
)
