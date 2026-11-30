# Alphabet Image Downloader

A small Streamlit app for finding child-friendly Pixabay photographs using curated A–Z vocabulary, choosing results, and downloading selected photographs in a ZIP with a source manifest.

## Requirements

- Python 3.11 or newer
- A Pixabay account and API key

## Run locally on Windows

1. Install Python 3.11+ from [python.org](https://www.python.org/downloads/) and enable the Python launcher during setup.
2. Open PowerShell in this project folder and create a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Obtain a Pixabay API key from [Pixabay API documentation](https://pixabay.com/api/docs/). Copy `.env.example` to `.env` and replace the placeholder with your key:

   ```text
   PIXABAY_API_KEY=your_real_key
   ```

   Keep `.env` private; it is excluded by `.gitignore`.

5. Start the app:

   ```powershell
   streamlit run app.py
   ```

## Tests

Run the mocked, offline tests with:

```powershell
python -m pytest
```

## Search behavior and Pixabay terms

Each letter has a separately editable vocabulary list in `vocabulary.py`. Searches use the Pixabay API `image_type=photo` and `safesearch=true` filters. Results are cached for 24 hours, deduplicated by image URL, and retained only when the returned tags include the searched vocabulary term. Requests are made only when a person clicks Search Images. Pixabay limits API usage to 100 calls per key per 60 seconds, requires caching search results for 24 hours, and disallows systematic mass downloads; this app caps each search at 100 images and does not perform background or automatic bulk searches. Images are downloaded only after the user selects them and asks for a ZIP.

Search previews and result cards identify Pixabay and link to each image's Pixabay page. Each ZIP includes `manifest.csv` with filenames, vocabulary words, source URLs and contributor attribution. Review Pixabay's [API documentation and terms](https://pixabay.com/api/docs/) and [Content License](https://pixabay.com/service/license-summary/) before using or sharing images. Pixabay disallows redistributing images on a standalone basis.

## Streamlit Community Cloud

Push the project to a repository, deploy `app.py`, and add `PIXABAY_API_KEY` in the app's Streamlit secrets settings. The app reads the key from either the environment or `st.secrets`.

