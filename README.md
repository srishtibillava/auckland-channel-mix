# Auckland Restaurants & Bars: Channel Mix and Dependency

A Streamlit dashboard analysing how 1,696 Auckland restaurant branches split their orders across in-store, Uber Eats, DoorDash and self-delivery.

**Live dashboard:** https://auckland-channel-mix.streamlit.app

**Built with:** Python, pandas, Plotly, Streamlit

**Dataset:** SkyCity Auckland Restaurants & Bars (1,696 branches, one monthly snapshot)

## Key findings

- Delivery is about 82% of orders; Uber Eats alone is 39.6%.
- Uber Eats and DoorDash carry 61% of orders but only about 5% of net profit (about $0.33 per order, against $10.31 in-store).
- 603 branches (35.6%) take at least 70% of orders from the two platforms combined.
- Channel mix is almost identical across subregions. Cuisine and segment drive dependence, not location.

## Dashboard features

- Channel mix overview with KPIs (aggregator dependence, in-store reliance, diversification score)
- Subregion channel heatmap and dominance table
- Cuisine and segment distribution charts
- Dependency risk panels with an adjustable threshold and a downloadable list of high-risk branches
- Profitability by channel and data validation checks
- Filters for subregion, cuisine and segment, and an In-Store vs Delivery toggle

## Run locally

    pip install -r requirements.txt
    streamlit run app.py

## Files

- app.py: dashboard code
- requirements.txt: Python dependencies
- SkyCity_Auckland_Restaurants___Bars.csv: dataset