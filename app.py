"""Streamlit interface for Alphabet Image Downloader."""

from __future__ import annotations

from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from image_search import DOTENV_PATH, ImageSearchError, get_api_key, search_images, test_pixabay_connection
from zip_generator import create_image_zip

load_dotenv(Path(__file__).resolve().parent / ".env", override=False)

st.set_page_config(page_title="Alphabet Image Downloader", page_icon="🔤", layout="wide")
st.markdown("""
<style>
  :root {
    color-scheme: dark;
    --bg: #15171B;
    --surface: #1D2026;
    --card: #242831;
    --orange: #FF8A24;
    --orange-light: #FFB15C;
    --text: #FFFFFF;
    --secondary: #C1C6D0;
    --muted: #929AA8;
    --border: #383E49;
  }
  .stApp, [data-testid="stAppViewContainer"] { background: var(--bg); color: var(--text); }
  .block-container { max-width: 1100px; padding: 2.25rem 1.5rem 4rem; }
  h1, h2, h3, h4, [data-testid="stHeading"] { color: var(--text) !important; letter-spacing: -0.025em; }
  p, li, label, [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] { color: var(--secondary); }
  [data-testid="stCaptionContainer"], [data-testid="stHelp"] { color: var(--muted) !important; }
  .hero { background: radial-gradient(ellipse at 90% 0%,rgba(255,138,36,.20),transparent 42%), linear-gradient(120deg,#22262E,#1D2026); border: 1px solid var(--border); border-radius: 18px; padding: 2rem; margin-bottom: 1.4rem; box-shadow: 0 12px 38px rgba(0,0,0,.22); }
  .hero h1 { color: var(--text) !important; margin: 0 0 .45rem; font-size: clamp(1.8rem,4vw,2.55rem); letter-spacing: .04em; }
  .hero p { color: var(--secondary) !important; font-size: 1.06rem; line-height: 1.6; margin: 0; max-width: 720px; }
  [data-testid="stVerticalBlockBorderWrapper"] { background: var(--surface); border: 1px solid var(--border) !important; border-radius: 16px !important; }
  [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] { background: var(--card); }
  div[data-testid="stSegmentedControl"] { width: 100%; }
  div[data-testid="stSegmentedControl"] [role="radiogroup"] { display: grid !important; grid-template-columns: repeat(auto-fit,minmax(42px,1fr)); gap: .5rem; width: 100%; }
  div[data-testid="stSegmentedControl"] button { justify-content: center; min-height: 46px; border: 1px solid var(--border) !important; border-radius: 11px !important; background: #292E37 !important; color: #FFFFFF !important; font-weight: 750 !important; }
  div[data-testid="stSegmentedControl"] button:hover { border-color: var(--orange) !important; box-shadow: 0 0 12px rgba(255,138,36,.18); }
  div[data-testid="stSegmentedControl"] button[aria-checked="true"] { background: var(--orange) !important; border-color: var(--orange) !important; color: #17191D !important; box-shadow: 0 0 16px rgba(255,138,36,.25); }
  div[data-testid="stSelectbox"] [data-baseweb="select"] > div, div[data-testid="stNumberInput"] [data-baseweb="input"] { background: #292E37 !important; border: 1px solid var(--border) !important; border-radius: 12px !important; }
  [role="listbox"], [role="option"] { background: var(--card) !important; color: var(--text) !important; }
  div[data-testid="stSelectbox"] [data-baseweb="select"] *, div[data-testid="stNumberInput"] input { color: var(--text) !important; }
  div[data-testid="stNumberInput"] button { color: var(--orange-light) !important; }
  div.stButton > button, div.stDownloadButton > button { border-radius: 12px; min-height: 2.9rem; font-weight: 750; border: 1px solid var(--border); background: #292E37; color: var(--text); }
  div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"] { background: linear-gradient(110deg,#FF8A24,#FFB15C); border-color: var(--orange); color: #17191D; box-shadow: 0 5px 20px rgba(255,138,36,.25); }
  div.stButton > button[kind="primary"]:hover, div.stDownloadButton > button[kind="primary"]:hover { background: linear-gradient(110deg,#FF9A3D,#FFC078); border-color: var(--orange-light); color: #17191D; box-shadow: 0 7px 26px rgba(255,138,36,.36); transform: translateY(-1px); }
  [data-testid="stCheckbox"] label { color: var(--secondary) !important; }
  [data-testid="stCheckbox"] input:checked + div { background: var(--orange) !important; border-color: var(--orange) !important; }
  [data-testid="stImage"] img { border-radius: 10px; object-fit: cover; aspect-ratio: 4 / 3; }
  .metric-note { color: var(--secondary); font-weight: 650; }
  .status-pill { display: inline-block; padding: .45rem .75rem; border-radius: 999px; font-size: .9rem; font-weight: 700; background: #292E37; border: 1px solid var(--border); }
  .status-connected { color: #35C98A; border-color: #35C98A; }
  .status-error { color: #FF5B5B; border-color: #FF5B5B; }
  .status-warn { color: #FFB15C; border-color: #FF8A24; }
  [data-testid="stAlert"] { background: var(--card); }
  @media (max-width: 760px) {
    .block-container { padding: 1.25rem .85rem 3rem; }
    .hero { padding: 1.2rem; border-radius: 14px; }
    div[data-testid="stSegmentedControl"] button { min-height: 42px; padding: .35rem .25rem; }
  }
  @media (max-width: 420px) {
    div[data-testid="stSegmentedControl"] [role="radiogroup"] { grid-template-columns: repeat(auto-fit,minmax(36px,1fr)); gap: .3rem; }
  }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🟠 ALPHABET IMAGE DOWNLOADER</h1><p>Discover realistic pictures for learning and teaching.</p></div>', unsafe_allow_html=True)

with st.container(border=True):
    st.subheader("Pixabay connection")
    if st.button("TEST PIXABAY CONNECTION", icon="🔌"):
        st.session_state.pixabay_connection = test_pixabay_connection()
    connection = st.session_state.get("pixabay_connection")
    if connection:
        css_state = "connected" if connection.status == "connected" else "error" if connection.status in {"missing", "invalid"} else "warn"
        st.markdown(f'<span class="status-pill status-{css_state}">{connection.status.replace("_", " ").upper()}</span> &nbsp; {connection.message}', unsafe_allow_html=True)
    else:
        if get_api_key():
            st.markdown('<span class="status-pill status-warn">NOT TESTED</span> &nbsp; An API key is configured. Run the test to verify the Pixabay connection.', unsafe_allow_html=True)
        else:
            st.markdown(f'<span class="status-pill status-error">MISSING KEY</span> &nbsp; Create {DOTENV_PATH} and add PIXABAY_API_KEY=your_key, or configure the key in Streamlit secrets.', unsafe_allow_html=True)
        st.caption("The connection test sends a small apple photo search to the official Pixabay API.")

with st.container(border=True):
    st.subheader("1. Choose a letter and image count")
    letters = [chr(code) for code in range(ord("A"), ord("Z") + 1)]
    if "letter_choice" not in st.session_state:
        st.session_state.letter_choice = "A"
    selected_letter = st.segmented_control("Select an alphabet", letters, default="A", key="letter_choice", width="stretch")
    col1, col2 = st.columns([1, 1], gap="large")
    with col1:
        count_option = st.segmented_control("Image count", ["10", "20", "30", "50", "100", "Custom"], default="10", key="image_count", width="stretch")
    with col2:
        custom_count = st.number_input("Custom number (1–100)", min_value=1, max_value=100, value=15, disabled=count_option != "Custom")
    desired_count = int(count_option) if count_option != "Custom" else int(custom_count)
    submitted = st.button("SEARCH IMAGES", type="primary", use_container_width=True, icon="🔍")

if submitted:
    if not (1 <= desired_count <= 100):
        st.error("Choose a number of images from 1 to 100.")
    else:
        try:
            search_progress = st.progress(0, text=f"Preparing {desired_count} vocabulary searches…")

            def update_search_progress(done: int, total: int, word: str) -> None:
                search_progress.progress(done / total, text=f"Searching {done} of {total}: {word.title()}")

            with st.spinner(f"Finding one photograph for each {selected_letter} word…"):
                outcome = search_images(selected_letter, desired_count, progress=update_search_progress)
            search_progress.empty()
            st.session_state.images = outcome.images
            st.session_state.search_letter = selected_letter
            st.session_state.search_warnings = outcome.warnings
            st.session_state.unavailable_words = outcome.unavailable_words
            st.session_state.selected_ids = {str(i) for i in range(len(outcome.images))}
            st.session_state.zip_data = None
            st.session_state.zip_errors = []
            st.session_state.zip_included = []
        except ImageSearchError as exc:
            if "search_progress" in locals():
                search_progress.empty()
            st.error(str(exc))

images = st.session_state.get("images", [])
if images:
    active_letter = st.session_state.get("search_letter", selected_letter)
    warnings = st.session_state.get("search_warnings", [])
    st.divider()
    st.subheader(f"2. Pick your {active_letter} pictures")
    if len(images) < desired_count and active_letter == selected_letter:
        st.info(f"Found {len(images)} of {desired_count} requested distinct vocabulary examples. You can download the available pictures.")
    unavailable_words = st.session_state.get("unavailable_words", [])
    if unavailable_words:
        st.warning("No suitable unique photo was found for: " + ", ".join(word.title() for word in unavailable_words))
    for warning in warnings[:3]:
        st.caption(warning)
    if len(warnings) > 3:
        st.caption(f"{len(warnings) - 3} more vocabulary searches had temporary errors.")

    col_a, col_b, col_c = st.columns([1, 1, 3])
    with col_a:
        if st.button("Select all", use_container_width=True):
            st.session_state.selected_ids = {str(i) for i in range(len(images))}
            st.rerun()
    with col_b:
        if st.button("Deselect all", use_container_width=True):
            st.session_state.selected_ids = set()
            st.rerun()

    selected_ids = st.session_state.setdefault("selected_ids", {str(i) for i in range(len(images))})
    st.markdown(f'<p class="metric-note">{len(images)} images found · {len(selected_ids)} images selected</p>', unsafe_allow_html=True)
    cols = st.columns(4, gap="medium")
    for index, item in enumerate(images):
        with cols[index % 4]:
            with st.container(border=True):
                st.image(item["preview_url"], use_container_width=True)
                st.markdown(f"**{item['word'].title()}**")
                st.caption(f"Photo by {item['photographer']} · Pixabay")
                st.markdown(f"[View on Pixabay]({item['source_url']})" if item.get("source_url") else "Source: Pixabay")
                checked = st.checkbox("✓ Selected" if str(index) in selected_ids else "Add to ZIP", value=str(index) in selected_ids, key=f"include_{active_letter}_{index}")
                if checked:
                    selected_ids.add(str(index))
                else:
                    selected_ids.discard(str(index))

    chosen = [item for index, item in enumerate(images) if str(index) in selected_ids]
    st.markdown("#### 3. Download your pictures")
    if st.button("DOWNLOAD SELECTED IMAGES", type="primary", disabled=not chosen, icon="📦", use_container_width=True):
        progress = st.progress(0, text="Starting downloads…")
        try:
            def update_progress(done: int, total: int, word: str) -> None:
                progress.progress(done / total, text=f"Downloading {word.title()} ({done}/{total})…")

            zip_data, included, errors = create_image_zip(active_letter, chosen, progress=update_progress)
            st.session_state.zip_data = zip_data
            st.session_state.zip_errors = errors
            st.session_state.zip_included = included
            progress.empty()
        except ValueError as exc:
            progress.empty()
            st.error(str(exc))
        except Exception:
            progress.empty()
            st.error("The ZIP file could not be created. Please try again.")

    if st.session_state.get("zip_data"):
        zip_data = st.session_state.zip_data
        included = st.session_state.get("zip_included", [])
        errors = st.session_state.get("zip_errors", [])
        st.success(f"Ready: {len(included)} pictures added to the ZIP file.")
        st.download_button(
            "Save ZIP file",
            data=zip_data,
            file_name=f"Alphabet_{active_letter}_Images.zip",
            mime="application/zip",
            type="primary",
            use_container_width=True,
        )
        if errors:
            st.warning(f"{len(errors)} selected image(s) could not be downloaded and were left out of the ZIP.")
            with st.expander("See skipped images"):
                for error in errors:
                    st.write(error)
elif "images" in st.session_state:
    st.info("No photographs were found. Try again later or choose another letter.")

with st.expander("About image sources and usage"):
    st.write("Search results are provided by Pixabay, and each image card links to its source page. The ZIP includes a manifest with source URLs and contributor names. Please review Pixabay’s current [Content License](https://pixabay.com/service/license-summary/) and [API terms](https://pixabay.com/api/docs/) for permitted use. Pixabay prohibits redistributing images on a standalone basis.")

