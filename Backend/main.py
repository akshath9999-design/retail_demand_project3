from pathlib import Path
from datetime import timedelta
from typing import Optional
import joblib, numpy as np, pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts'
if not (ART/'demand_model.pkl').exists():
    raise RuntimeError('Run notebooks/demand_forecasting.ipynb first to generate artifacts/demand_model.pkl')
model=joblib.load(ART/'demand_model.pkl')  # load only locally trusted pickle files
history=pd.read_csv(ART/'history.csv',parse_dates=['date'],dtype={'store_id':str,'product_id':str})
history=history.sort_values(['store_id','product_id','date'])
app=FastAPI(title='Retail Demand and Procurement API',version='1.0')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5500','http://127.0.0.1:5500','http://localhost:3000'],allow_credentials=False,allow_methods=['GET','POST'],allow_headers=['*'])

class PredictRequest(BaseModel):
    store_id:str
    product_id:str
    on_hand:Optional[float]=Field(default=None,ge=0)
    on_order:float=Field(default=0,ge=0)
    backorders:float=Field(default=0,ge=0)
    lead_time_days:int=Field(default=7,ge=1,le=365)
    safety_days:int=Field(default=3,ge=0,le=365)

@app.get('/health')
def health():return {'status':'ok','historical_end':str(history.date.max().date())}

@app.get('/products')
def products():
    last=history.sort_values('date').groupby(['store_id','product_id'],as_index=False).tail(1)
    return [{'store_id':r.store_id,'product_id':r.product_id,'last_date':str(r.date.date()),'last_inventory':float(r.inventory_level)} for r in last.itertuples(index=False)]

@app.post('/predict')
def predict(req:PredictRequest):
    h=history[(history.store_id==req.store_id)&(history.product_id==req.product_id)].sort_values('date')
    if len(h)<14:raise HTTPException(404,'Unknown SKU/store or fewer than 14 historical days')
    # The last 14 records must be consecutive calendar days.
    tail=h.tail(14)
    if not tail.date.diff().dropna().eq(pd.Timedelta(days=1)).all():
        raise HTTPException(422,'Latest 14 historical records are not consecutive days')
    values=tail.units_sold.to_numpy(dtype=float)
    target_date=tail.date.iloc[-1]+timedelta(days=1)
    row={'store_id':req.store_id,'product_id':req.product_id,
         'lag_1':values[-1],'lag_7':values[-7],'lag_14':values[-14],
         'rolling_mean_7':float(values[-7:].mean()),'rolling_mean_14':float(values.mean()),
         'day_of_week':target_date.dayofweek,'month':target_date.month,
         'day_of_month':target_date.day,'is_weekend':int(target_date.dayofweek>=5)}
    daily=max(0,float(model.predict(pd.DataFrame([row]))[0]))
    on_hand=float(req.on_hand if req.on_hand is not None else tail.inventory_level.iloc[-1])
    position=on_hand+req.on_order-req.backorders
    lead_demand=daily*req.lead_time_days
    reorder_point=daily*(req.lead_time_days+req.safety_days)
    risk='HIGH' if position<lead_demand else 'MEDIUM' if position<reorder_point else 'LOW'
    return {'store_id':req.store_id,'product_id':req.product_id,'forecast_date':str(target_date.date()),
            'predicted_daily_units':round(daily,2),'on_hand':on_hand,
            'inventory_position':round(position,2),'lead_time_demand':round(lead_demand,2),
            'reorder_point':round(reorder_point,2),'risk_level':risk,
            'suggested_order_units':int(np.ceil(max(0,reorder_point-position))),
            'note':'Risk is rule-based; inventory is user-provided or last historical snapshot, not live.'}
