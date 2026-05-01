# PDF Font Inspector

Upload a PDF and instantly see every font it uses — along with the closest equivalent available in PowerPoint.

## What it does

- Reads all embedded fonts from any PDF
- Shows the font name, type (TrueType, Type 1, etc.), and its PowerPoint equivalent
- Labels each font as **Available** (standard Office font), **Mapped** (known substitute), or **Custom** (needs to be installed)

## Requirements

- Python 3.9 or later
- pip

## Setup

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/pdf-font-inspector.git
cd pdf-font-inspector

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the server
python3 -m uvicorn app:app --port 8000
```

Then open **http://127.0.0.1:8000** in your browser.

## Usage

1. Drag and drop a PDF onto the page (or click **Browse Files**)
2. The tool scans the PDF's embedded font tables
3. A table appears showing every font, its type, the PPT equivalent, and its availability status

No files are stored — everything is processed in memory and discarded after the response.
