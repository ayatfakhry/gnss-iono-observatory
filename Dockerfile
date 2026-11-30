FROM python:3.11-slim

WORKDIR /app

# wkhtmltopdf builds report.pdf from docs/report.html; the rest is the analysis itself.
RUN apt-get update && apt-get install -y --no-install-recommends wkhtmltopdf \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN pip install --no-cache-dir -e .

# Regenerate the gradient table and figure from the IONEX maps already in data/,
# then the summary tables, the site pages and the PDF.
CMD ["sh", "-c", "python -m gnssobs.gradient && python -m gnssobs.report && python scripts/build_results.py && python scripts/build_site.py && wkhtmltopdf --enable-local-file-access --quiet docs/report.html report.pdf"]
