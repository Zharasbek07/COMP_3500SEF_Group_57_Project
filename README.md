# COMP3500SEF Group57 Project

# Data Analysis Software — Developer Guide

## 1. Project overview

This is a small Flask web application for analyzing CSV datasets. The backend reads and preprocesses uploaded data with pandas, calculates descriptive statistics and independent-samples t-tests with SciPy, creates histograms with Matplotlib, and generates PDF reports with FPDF. The browser interface is implemented in the HTML template with JavaScript.

## 2. Project structure

```text
project-root/
├── README.md
└── webpage/
    ├── app.py
    ├── requirements.txt
    ├── sample_data/
    │   └── test.csv
    └── templates/
        └── index.html
```

*   `webpage/app.py` — Flask application and API endpoints.
*   `webpage/templates/index.html` — user interface and browser-side request handling.
*   `webpage/requirements.txt` — Python package dependencies.
*   `webpage/sample_data/test.csv` — Sample data for quick testing.

## 3. Prerequisites

*   Python 3 (Python 3.11 is a suitable choice for this project).
*   A web browser.
*   A terminal or command prompt.

The project does not currently pin dependency versions or declare a supported Python-version range.

## 4. Set up and run
First download the app.zip [Click here redirect to download](https://github.com/Zharasbek07/COMP_3500SEF_Group_57_Project/releases/latest).  
Unzip the app.zip file you downloaded.  
At the same directory as app.py, open cmd or terminal.  
Run these commands from the `app` directory, where `app.py` and `requirements.txt` are located.

### Windows

```bash
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

### macOS or Linux

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python app.py
```

If the virtual environment already exists, skip its creation. Keep the terminal open while the server is running. The app uses Flask's development server and is available at: `http://127.0.0.1:5000`. Stop the server with `Ctrl+C`.

## 5. Application workflow

1.  **Upload:** The browser sends the selected CSV and missing-value strategy to `/upload`.
2.  **Preprocess:** The backend reads the CSV and either drops rows with missing values, fills numeric missing values with the mean, or fills them with the median. Mean and median strategies do not fill missing text values.
3.  **Analyze:** The user selects numerical columns from the interface. The backend uses SciPy and Pandas to calculate descriptive statistics and independent-samples t-tests, or Matplotlib to generate histograms. Users can optionally adjust the p-value threshold for the t-test.
4.  **Export:** The `/export` endpoint creates a PDF containing the selected analysis and, optionally, the processed dataset. The preview displays up to the first three processed rows. Imputed values are marked in the preview and in the PDF's included data table.

## 6. CSV and report behavior

*   Uploads must have a filename ending in lowercase `.csv`.
*   The interface checks for a 5 MB maximum in the browser. The backend currently does not enforce that limit.
*   The PDF includes the processed dataset, not the original unprocessed CSV.
*   PDF dataset tables are split into pages of up to 12 columns per group.

## 7. Troubleshooting

*   **A Python module cannot be imported:** Make sure dependencies were installed into the same virtual environment used to launch the app. Run the environment's Python with `-m pip install -r requirements.txt`.
*   **The browser cannot connect:** Confirm that the Flask process is still running and that the browser is using `http://127.0.0.1:5000`.
*   **No numeric columns appear:** Check the CSV headers and values. The application only offers columns pandas recognizes as numeric.
*   **A request returns an error:** Upload a CSV first and ensure the request uses the expected fields and valid column names.

## 8. Glossary

*   **CSV (Comma-Separated Values):** A plain text file format used to store tabular data, where values are separated by commas.
*   **PDF (Portable Document Format):** A file format used to present and exchange documents reliably, independent of software or hardware.
*   **T-Test:** A statistical hypothesis test used to determine if there is a significant difference between the means of two groups.
*   **P-Value:** A measure used in statistical testing to help you decide whether to reject the null hypothesis. A lower p-value indicates stronger evidence against the null hypothesis.
*   **Histogram:** A graph showing the distribution of numerical data by grouping it into ranges (bins).
*   **Missing Value / Imputation:** When a cell in a dataset is empty. The system can either "Drop" (delete the row) or "Auto Fill" (impute the missing number using the column's average/median).
