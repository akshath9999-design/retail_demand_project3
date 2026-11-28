# Retail Product Demand Estimation and Stockout Risk Analysis – III

Stakeholders: supply chain and procurement teams.

## Setup
1. Install Python 3.10+ and run `python -m pip install -r requirements.txt` from this project directory.
2. Open Jupyter with `jupyter lab`, then open `notebooks/demand_forecasting.ipynb` and run all cells top to bottom. The notebook downloads the Kaggle dataset through `kagglehub` (may require Kaggle authentication), trains and evaluates models, and writes `artifacts/demand_model.pkl`, `history.csv`, `metadata.json`.
3. In a terminal at the **project root**, start the backend: `uvicorn Backend.main:app --reload --port 8000`.
4. Test `http://127.0.0.1:8000/docs` and `http://127.0.0.1:8000/health`.
5. In a second terminal: `python -m http.server 5500 --directory Frontend`. Open `http://127.0.0.1:5500`.
6. Optionally run `ngrok http 8000` and send a POST request to `https://YOUR-NGROK-DOMAIN/predict` in Postman with JSON:
```json
{"store_id":"S001","product_id":"P0001","on_hand":40,"on_order":0,"backorders":0,"lead_time_days":7,"safety_days":3}
```
**Important:** Replace the store/product IDs with actual values from GET `/products`. The examples above are placeholders and may not exist in the dataset.

## Modeling methodology
Next-day units sold per store/product are estimated from 1, 7, 14 day lags, prior 7/14 day rolling averages, SKU/store IDs, and target-date calendar variables. No target-day inventory or sales are passed to the model. Dates are split chronologically; candidate models are chosen on validation data and evaluated on held-out test data. Stockout risk is a rule using user-provided inventory position and an illustrative constant daily forecast through lead time, not a trained classifier. Actual stockout labels and live inventory are not available; historical inventory is for demo only.

## Deployment caution
The ngrok endpoint is public and has no authentication. Use only synthetic/non-sensitive demo data. Do not deploy this development API as a production service. Joblib pickle files must be loaded only from trusted sources. The API forecasts one day after each SKU's last historical date; it does not automatically forecast arbitrary future dates or refresh inventory.
