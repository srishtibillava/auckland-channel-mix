# Auckland Restaurants & Bars: Channel Mix and Dependency

Streamlit dashboard analysing order channels (in-store, Uber Eats, DoorDash, self-delivery) across 1,696 Auckland restaurant branches.

**Live app:** https://auckland-channel-mix.streamlit.app

## Key findings
- Delivery is about 82% of orders; Uber Eats alone is 39.6%.
- Aggregators carry 61% of orders but only about 5% of net profit.
- Channel mix barely differs by subregion; cuisine and segment drive it.
- 35.6% of branches take 70%+ of orders from Uber Eats and DoorDash combined.

## Run locally
pip install -r requirements.txt
streamlit run app.py

## Files
- app.py: dashboard code
- SkyCity_Auckland_Restaurants___Bars.csv: dataset
- requirements.txt: dependencies
