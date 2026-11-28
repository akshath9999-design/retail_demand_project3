const API='http://127.0.0.1:8000';
const $=id=>document.getElementById(id);
let entries=[];
function setOptions(id,values){$(id).replaceChildren(...values.map(value=>{const opt=document.createElement('option');opt.value=value;opt.textContent=value;return opt;}));}
function updateProducts(){const products=[...new Set(entries.filter(e=>e.store_id===$('store').value).map(e=>e.product_id))];setOptions('product',products);updateInventory();}
function updateInventory(){const item=entries.find(e=>e.store_id===$('store').value&&e.product_id===$('product').value);if(item)$('on_hand').value=Math.round(item.last_inventory);}
async function init(){try{const res=await fetch(`${API}/products`);if(!res.ok)throw new Error('API not ready');entries=await res.json();setOptions('store',[...new Set(entries.map(e=>e.store_id))]);updateProducts();}catch(err){$('message').textContent='Cannot reach API. Start Uvicorn first: '+err.message;}}
$('store').addEventListener('change',updateProducts);$('product').addEventListener('change',updateInventory);
$('form').addEventListener('submit',async e=>{e.preventDefault();$('message').textContent='';$('result').hidden=true;
const payload={store_id:$('store').value,product_id:$('product').value,on_hand:Number($('on_hand').value),on_order:Number($('on_order').value),backorders:Number($('backorders').value),lead_time_days:Number($('lead').value),safety_days:Number($('safety').value)};
try{const res=await fetch(`${API}/predict`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const data=await res.json();if(!res.ok)throw new Error(typeof data.detail==='string'?data.detail:JSON.stringify(data.detail));
$('date').textContent=data.forecast_date;$('demand').textContent=data.predicted_daily_units;$('risk').textContent=data.risk_level;$('risk').className=data.risk_level.toLowerCase();$('order').textContent=data.suggested_order_units;$('position').textContent=data.inventory_position;$('point').textContent=data.reorder_point;$('result').hidden=false;
}catch(err){$('message').textContent=err.message;}});
init();
