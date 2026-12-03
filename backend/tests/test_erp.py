"""API integration tests use an isolated SQLite database; no real customer data."""
import os, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
_tmp=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+str(Path(_tmp.name)/'test.db')
os.environ['SEED_DEMO']='false'
os.environ['JWT_SECRET']='test-only-key-do-not-use-in-production-0123456789'
from app.main import app
from app.db import Base,engine

@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as c: yield c

def auth(client,email='a@example.com'):
    r=client.post('/api/v1/auth/register',json={'email':email,'password':'TestPassword123!','company':'Test Company','name':'Test Admin'})
    assert r.status_code==201,r.text
    return {'Authorization':'Bearer '+r.json()['access_token']}
def post(c,h,path,data=None,status=201):
    r=c.post('/api/v1'+path,headers=h,json=data); assert r.status_code==status,r.text; return r.json()
def get(c,h,path):
    r=c.get('/api/v1'+path,headers=h); assert r.status_code==200,r.text; return r.json()
def masters(c,h,tax=0):
    p=post(c,h,'/products',{'name':'Keyboard','sku':'KB1','category':'Electronics','price':1200,'tax':tax,'reorder':10}); s=post(c,h,'/parties/suppliers',{'name':'Supplier'}); cu=post(c,h,'/parties/customers',{'name':'Customer'}); return p,s,cu
def order(c,h,kind,party,product,qty,price): return post(c,h,f'/{kind}/orders',{'party_id':party['id'],'lines':[{'product_id':product['id'],'quantity':qty,'unit_price':price}]})
def step(c,h,kind,o,action,status=200): return post(c,h,f'/{kind}/orders/{o["id"]}/{action}',status=status)
def receive(c,h,p,s,qty=100):
    o=order(c,h,'purchases',s,p,qty,800); step(c,h,'purchases',o,'confirm'); step(c,h,'purchases',o,'receive'); return o

def test_end_to_end(client):
    h=auth(client); p,s,cu=masters(client,h); po=receive(client,h,p,s); so=order(client,h,'sales',cu,p,20,1200); step(client,h,'sales',so,'confirm')
    stock=get(client,h,'/inventory/stock')[0]; assert (stock['stock'],stock['reserved'],stock['available'])==(100,20,80)
    step(client,h,'sales',so,'dispatch'); stock=get(client,h,'/inventory/stock')[0]; assert (stock['stock'],stock['reserved'])==(80,0)
    inv=next(i for i in get(client,h,'/invoices') if i['kind']=='sales'); assert Decimal(inv['total'])==24000
    post(client,h,'/payments',{'invoice_id':inv['id'],'amount':10000,'method':'UPI','reference':'P1'}); assert next(i for i in get(client,h,'/invoices') if i['id']==inv['id'])['status']=='Partial'
    post(client,h,'/payments',{'invoice_id':inv['id'],'amount':14000,'method':'Bank transfer','reference':'P2'})
    d=get(client,h,'/dashboard/summary'); assert (d['revenue'],d['cogs'],d['profit'],d['stock_value'],d['receivable'],d['payable'])==(24000,16000,8000,64000,0,80000)
    lines=get(client,h,'/finance/journal'); assert sum(Decimal(l['debit']) for l in lines)==sum(Decimal(l['credit']) for l in lines)
    assert sum(Decimal(str(l['debit'])) for l in d['accounts'])==sum(Decimal(str(l['credit'])) for l in d['accounts'])
    r=client.get(f'/api/v1/invoices/{inv["id"]}/pdf',headers=h); assert r.status_code==200 and r.content.startswith(b'%PDF')
    bill=next(i for i in get(client,h,'/invoices') if i['kind']=='purchases'); post(client,h,'/payments',{'invoice_id':bill['id'],'amount':80000,'method':'Bank transfer','reference':'P3'}); assert get(client,h,'/dashboard/summary')['payable']==0

def test_tax_duplicate_and_overpayment(client):
    h=auth(client); p,s,cu=masters(client,h,18); receive(client,h,p,s,10); so=order(client,h,'sales',cu,p,2,1200); assert Decimal(so['total'])==2832; step(client,h,'sales',so,'confirm'); step(client,h,'sales',so,'dispatch'); step(client,h,'sales',so,'dispatch',409)
    i=next(i for i in get(client,h,'/invoices') if i['kind']=='sales'); data={'invoice_id':i['id'],'amount':100,'method':'Cash','reference':'P1'}; post(client,h,'/payments',data); post(client,h,'/payments',data,409); post(client,h,'/payments',{**data,'reference':'P2','amount':3000},409)
    assert len(get(client,h,'/payments'))==1

def test_tenant_and_roles(client):
    a=auth(client); b=auth(client,'b@example.com'); p,s,cu=masters(client,a); assert get(client,b,'/products')==[]
    r=client.patch(f'/api/v1/products/{p["id"]}',headers=b,json={'name':'Hack','sku':'KB','category':'X','price':1}); assert r.status_code==404
    bparty=post(client,b,'/parties/customers',{'name':'B customer'}); post(client,b,'/sales/orders',{'party_id':bparty['id'],'lines':[{'product_id':p['id'],'quantity':1,'unit_price':1}]},404)
    post(client,a,'/users',{'name':'Auditor','email':'audit@example.com','password':'TestPassword123!','role':'auditor'}); login=client.post('/api/v1/auth/login',json={'email':'audit@example.com','password':'TestPassword123!'}); h={'Authorization':'Bearer '+login.json()['access_token']}; assert len(get(client,h,'/products'))==1; post(client,h,'/products',{'name':'Forbidden','sku':'X','category':'X','price':1},403)
    assert client.get('/api/v1/products').status_code==401

def test_cancel_and_concurrency(client):
    h=auth(client); p,s,cu=masters(client,h); receive(client,h,p,s,10); a=order(client,h,'sales',cu,p,8,1200); b=order(client,h,'sales',cu,p,8,1200)
    def confirm(o): return client.post(f'/api/v1/sales/orders/{o["id"]}/confirm',headers=h).status_code
    with ThreadPoolExecutor(max_workers=2) as pool: result=list(pool.map(confirm,[a,b]))
    assert sorted(result)==[200,409]; winner=a if result[0]==200 else b; loser=b if result[0]==200 else a
    step(client,h,'sales',winner,'cancel'); step(client,h,'sales',loser,'confirm'); assert get(client,h,'/inventory/stock')[0]['available']==2

def test_validation_and_atomic_rollback(client):
    h=auth(client); p,s,cu=masters(client,h); receive(client,h,p,s,3); p2=post(client,h,'/products',{'name':'Mouse','sku':'M2','category':'Electronics','price':400}); o=post(client,h,'/sales/orders',{'party_id':cu['id'],'lines':[{'product_id':p2['id'],'quantity':1,'unit_price':400},{'product_id':p['id'],'quantity':1,'unit_price':1200}]}); step(client,h,'sales',o,'confirm',409); assert all(r['reserved']==0 for r in get(client,h,'/inventory/stock'))
    post(client,h,'/products',{'name':'Bad','sku':'BAD','category':'X','price':-1},422)
    post(client,h,'/sales/orders',{'party_id':cu['id'],'lines':[{'product_id':p['id'],'quantity':0,'unit_price':1}]},422)

def test_register_and_company_settings(client):
    h=auth(client); r=post(client,h,'/registers/projects',{'name':'Launch','status':'To Do','data':{'Owner':'Alex'}}); q=client.patch(f'/api/v1/registers/projects/{r["id"]}',headers=h,json={'name':'Launch','status':'Completed','data':{'Owner':'Alex'}}); assert q.status_code==200; assert get(client,h,'/registers/projects')[0]['status']=='Completed'
    assert client.patch('/api/v1/company',headers=h,json={'name':'Updated company','gstin':'','address':'India'}).status_code==200
    assert get(client,h,'/company')['name']=='Updated company'; assert len(get(client,h,'/audit-logs'))>=3

def test_demo_inquiry(client, monkeypatch):
    from app.db import SessionLocal
    from app.models import Inquiry
    from sqlalchemy import select
    payload={'name':'Demo Visitor','email':'visitor@example.test','phone':'','subject':'Portfolio tour','message':'I would like to explore the fictional ERP demo.'}
    r=client.post('/api/v1/public/inquiries',json=payload)
    assert r.status_code==201 and r.json()['status']=='saved'
    with SessionLocal() as db:
        row=db.scalar(select(Inquiry).where(Inquiry.id==r.json()['id']))
        assert row.email==payload['email'] and row.message==payload['message']
    assert client.post('/api/v1/public/inquiries',json={**payload,'email':'invalid'}).status_code==422
    monkeypatch.setenv('ENABLE_DEMO_INQUIRIES','false')
    assert client.post('/api/v1/public/inquiries',json=payload).status_code==403
