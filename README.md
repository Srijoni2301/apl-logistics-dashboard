# APL Logistics - Customer, Product, and Profitability Performance Dashboard

A Business Analyst internship capstone project built for APL Logistics. The dashboard turns raw order-level supply chain data into a live, filterable view of where the business actually makes (and loses) money, by customer, product, discount level, and market.

## About the project

Not all customers are equally profitable, and high sales don't always mean high profit. This project digs into order-level data to answer a simple question leadership keeps asking: which customers, products, and markets truly generate value for the business, and which ones only look good on the surface?

The work covers data cleaning, exploratory analysis, and a full interactive dashboard, backed by a research paper and an executive summary.

## Related links

- Research Paper: https://drive.google.com/file/d/1fhgxmFp43ga1lwKHl_89wz4Qx-ghiSZJ/view?usp=sharing
- Executive Summary: https://drive.google.com/file/d/1hOkQxnjIQ3U4FXBq-_13HuJuFRwJiF81/view?usp=sharing
- Live Dashboard: https://apl-logistics-interactive-dashboard.streamlit.app/
- Project Explanation Video: https://youtu.be/6SRJqayXElI 

## Features

- **Data Quality panel** - runs automatically on every file load, flags (never drops) duplicate-looking columns, and fixes common issues like shifted addresses and missing names
- **5 live filters** - Customer Segment, Category, Product, Market, and a Discount Rate slider, all wired into every KPI and chart on the page
- **4 analysis tabs**
  - Revenue & Profit Overview - year-over-year trend, margin by discount band, top products, profit by market
  - Customer Value - top and bottom customers by profit, value-tier breakdown (Loss-Making / Low / Medium / High Value)
  - Product & Category Performance - top products, a Category x Market margin heatmap
  - Discount Impact Analyzer - margin by discount band, plus a "what-if" slider to check the historical margin at any discount rate
- **Teal & Coral color palette** - teal for steady, ordinary figures, coral reserved as the one accent color for anything that needs attention, like loss-making customers

## Key findings

- Total Revenue: $36.78M | Total Profit: $3.97M | Overall Margin: 10.78%
- The top 27.3% of customers (High Value tier) generate 95.1% of all profit
- Margin erodes steadily as discounts rise, from 13.1% with no discount down to 9.4% at 20-25% discount, with the drop accelerating past the 10% mark
- Customer Segment (Consumer / Corporate / Home Office) does **not** predict customer value, all three segments split into the same value tiers at almost the same rate
- Germany stands out as a real example of strong revenue but weak margin: 4th highest revenue of any country, lowest margin among the top 15
- No product category is loss-making overall; losses only show up at the individual product and country level, not the broad category or market level

Full detail, methodology, and limitations are in the research paper (linked below).

## Tech stack

- Python
- Streamlit (web app framework)
- Pandas (data cleaning and analysis)
- Plotly (interactive charts)

## File structure

```
app.py              - main Streamlit app: sidebar, filters, tabs, layout
data_cleaning.py     - idempotent data cleaning (safe to re-run, never drops or adds columns)
analysis.py          - filtering and summary-table logic
charts.py            - Plotly chart builders
requirements.txt     - Python dependencies
```

## Running it locally

```bash
# 1. Clone the repo
git clone https://github.com/Srijoni2301/apl-logistics-dashboard
cd apl-logistics-dashboard

# 2. Create a virtual environment (optional but recommended)
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

## Data

The dashboard works with an order-level supply chain dataset covering customer, product, discount, shipping, and profitability fields. Column-level details and the full cleaning methodology are documented in the research paper.

## Author

**Srijoni Choudhary**
Business Analyst Intern
Munich, Germany

