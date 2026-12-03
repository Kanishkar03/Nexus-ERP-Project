import os, io, csv
from contextlib import asynccontextmanager
from decimal import Decimal
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from reportlab.pdfgen import canvas
from .db import Base, engine, SessionLocal, db_session
from .models import *
from .schemas import *
from .security import *
from .services import *
REGISTERS={
 'crm': ['Contact','Email','Expected value','Stage'], 'quotations':['Customer','Amount','Valid until'], 'warehouse':['Location','Manager','Capacity'], 'employees':['Employee code','Department','Designation','Email'], 'attendance':['Employee','Date','Check in','Check out'], 'leave':['Employee','From','To','Leave type'], 'payroll':['Employee','Period','Gross salary','Deductions'], 'projects':['Owner','Due date','Budget'], 'tasks':['Project','Assignee','Due date','Priority'], 'assets':['Asset code','Assigned to','Purchase cost','Location'], 'support':['Customer','Priority','Assignee','Description'], 'approvals':['Request type','Requested by','Amount','Reason'], 'categories':['Description'], 'departments':['Manager'], 'expenses':['Category','Amount','Date'], 'notifications':['Message']}

def demo_seed():
    with SessionLocal.begin() as db:
        if db.scalar(select(User).where(User.email=='admin@nexus.demo')): return
        c=Company(name='Northstar Trading Co.',email='admin@nexus.demo',settings={'gstin':'','address':'Bengaluru, India'}); db.add(c); db.flush()
        u=User(company_id=c.id,email=c.email,name='Alex Morgan',role='admin',password_hash=password_hash('NexusDemo123!')); db.add(u); db.flush()
        customer=Party(company_id=c.id,kind='customers',name='Studio North',email='hello@example.com'); supplier=Party(company_id=c.id,kind='suppliers',name='Atlas Components'); db.add_all([customer,supplier]); db.flush()
        for i,(name,sku,cat,price,cost,qty) in enumerate([('Wireless Keyboard','WK-001','Electronics',1200,800,100),('USB-C Hub','UH-002','Accessories',2400,1450,38),('Desk Lamp','DL-003','Office supplies',1800,1000,9),('Wireless Mouse','WM-004','Electronics',850,450,75),('Notebook Set','NB-005','Office supplies',450,220,120)]):
            p=Product(company_id=c.id,name=name,sku=sku,category=cat,price=price,tax=0,reorder=15,cost=0); db.add(p); db.flush()
            o=create_order(db,u,'purchases',OrderIn(party_id=supplier.id,lines=[LineIn(product_id=p.id,quantity=qty,unit_price=cost)])); transition(db,u,'purchases',o['id'],'confirm'); transition(db,u,'purchases',o['id'],'receive')
            if i!=2:
                o=create_order(db,u,'sales',OrderIn(party_id=customer.id,lines=[LineIn(product_id=p.id,quantity=qty//4,unit_price=price)])); transition(db,u,'sales',o['id'],'confirm'); transition(db,u,'sales',o['id'],'dispatch')
                inv=db.scalar(select(Invoice).where(Invoice.order_id==o['id'])); record_payment(db,u,PaymentIn(invoice_id=inv.id,amount=inv.total/2,method='Bank transfer',reference=f'DEMO-{i}'))
        for module,name,status,data in [('employees','Priya Sharma','Active',{'Department':'Operations','Designation':'Manager','Employee code':'EMP-001'}),('crm','Horizon Retail','Qualified',{'Contact':'Sam','Expected value':'85000'}),('warehouse','Main warehouse','Active',{'Location':'Bengaluru','Capacity':'5000'}),('projects','Q4 distribution rollout','In Progress',{'Owner':'Priya','Due date':'2026-12-30'}),('support','Delivery address update','Open',{'Customer':'Studio North','Priority':'Medium'}),('approvals','Office supplies request','Pending',{'Request type':'Expense','Amount':'4500'})]: db.add(Record(company_id=c.id,module=module,name=name,status=status,data=data))
@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    if os.getenv('SEED_DEMO','true').lower()=='true': demo_seed()
    yield
app=FastAPI(title='NexusERP API',version='2.0.0',lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://nexuserp-platform.netlify.app",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
from fastapi import APIRouter
api=APIRouter(prefix='/api/v1')
@app.get('/health')
def health(): return {'status':'ok'}
@api.post('/auth/login')
def login(data:Login,db=Depends(db_session, scope="function")):
    user=db.scalar(select(User).where(User.email==data.email.lower()))
    if not user or not user.active or not verify(data.password,user.password_hash): raise HTTPException(401,'Invalid email or password')
    return {'access_token':token(user),'token_type':'bearer'}
@api.post('/auth/register',status_code=201)
def register(data:Register,db=Depends(db_session, scope="function")):
    email=data.email.lower()
    if '@' not in email: raise HTTPException(422,'Enter a valid email')
    if db.scalar(select(User).where(User.email==email)): raise HTTPException(409,'Email already registered')
    c=Company(name=data.company,email=email,settings={}); db.add(c); db.flush(); u=User(company_id=c.id,name=data.name,email=email,password_hash=password_hash(data.password),role='admin'); db.add(u); db.flush(); return {'access_token':token(u),'token_type':'bearer'}
@api.get('/auth/me')
def me(user=Depends(current_user),db=Depends(db_session, scope="function")):
    return {**serial(user),'company':db.get(Company,user.company_id).name}
@api.get('/company')
def company(user=Depends(current_user),db=Depends(db_session, scope="function")): return serial(db.get(Company,user.company_id))
@api.patch('/company')
def change_company(data:SettingsIn,user=Depends(current_user),db=Depends(db_session, scope="function")):
    allow(user,'company',True); c=lock_company(db,user); c.name=data.name; c.settings={'gstin':data.gstin,'address':data.address}; audit(db,user,'company','Updated settings',c); return serial(c)
@api.get('/users')
def users(user=Depends(current_user),db=Depends(db_session, scope="function")): allow(user,'users'); return [serial(x) for x in rows(db,User,user)]
@api.post('/users',status_code=201)
def new_user(data:NewUser,user=Depends(current_user),db=Depends(db_session, scope="function")):
    allow(user,'users',True); lock_company(db,user)
    if '@' not in data.email: raise HTTPException(422,'Enter a valid email')
    if db.scalar(select(User).where(User.email==data.email.lower())): raise HTTPException(409,'Email already registered')
    x=User(company_id=user.company_id,email=data.email.lower(),name=data.name,role=data.role,password_hash=password_hash(data.password)); db.add(x); db.flush(); audit(db,user,'users','Created user',x); return serial(x)
@api.get('/products')
def products(user=Depends(current_user),db=Depends(db_session, scope="function")):
    if user.role not in ('sales','purchase'): allow(user,'products')
    return [{**serial(p),'available':p.stock-p.reserved} for p in rows(db,Product,user)]
@api.post('/products',status_code=201)
def product_create(data:ProductIn,user=Depends(current_user),db=Depends(db_session, scope="function")):
    allow(user,'products',True); lock_company(db,user)
    if db.scalar(select(Product).where(Product.company_id==user.company_id,Product.sku==data.sku)): raise HTTPException(409,'SKU already exists')
    p=Product(company_id=user.company_id,**data.model_dump()); db.add(p); db.flush(); audit(db,user,'products','Created product',p); return serial(p)
@api.patch('/products/{id}')
def product_edit(id:int,data:ProductIn,user=Depends(current_user),db=Depends(db_session, scope="function")):
    allow(user,'products',True); lock_company(db,user); p=scoped(db,Product,user,id)
    if db.scalar(select(Product).where(Product.company_id==user.company_id,Product.sku==data.sku,Product.id!=id)): raise HTTPException(409,'SKU already exists')
    for k,v in data.model_dump().items(): setattr(p,k,v)
    audit(db,user,'products','Updated product',p); return serial(p)
@api.get('/parties/{kind}')
def parties(kind:str,user=Depends(current_user),db=Depends(db_session, scope="function")):
    if kind not in ('customers','suppliers'): raise HTTPException(404,'Unknown party type')
    if user.role!='inventory': allow(user,kind)
    return [serial(x) for x in rows(db,Party,user,Party.kind==kind)]
@api.post('/parties/{kind}',status_code=201)
def party_create(kind:str,data:PartyIn,user=Depends(current_user),db=Depends(db_session, scope="function")):
    if kind not in ('customers','suppliers'): raise HTTPException(404,'Unknown party type')
    allow(user,kind,True); lock_company(db,user); p=Party(company_id=user.company_id,kind=kind,**data.model_dump()); db.add(p); db.flush(); audit(db,user,kind,'Created contact',p); return serial(p)
@api.patch('/parties/{kind}/{id}')
def party_edit(kind:str,id:int,data:PartyIn,user=Depends(current_user),db=Depends(db_session, scope="function")):
    allow(user,kind,True); lock_company(db,user); p=scoped(db,Party,user,id)
    if p.kind!=kind: raise HTTPException(404,'Contact not found')
    for k,v in data.model_dump().items(): setattr(p,k,v)
    audit(db,user,kind,'Updated contact',p); return serial(p)
@api.get('/{kind}/orders')
def orders(kind:str,user=Depends(current_user),db=Depends(db_session, scope="function")):
    if kind not in ('sales','purchases'): raise HTTPException(404,'Unknown order type')
    allow(user,kind); return [order_data(db,user,x) for x in rows(db,Order,user,Order.kind==kind)]
@api.post('/{kind}/orders',status_code=201)
def order_create(kind:str,data:OrderIn,user=Depends(current_user),db=Depends(db_session, scope="function")):
    if kind not in ('sales','purchases'): raise HTTPException(404,'Unknown order type')
    return create_order(db,user,kind,data)
@api.post('/{kind}/orders/{id}/{action}')
def order_action(kind:str,id:int,action:str,user=Depends(current_user),db=Depends(db_session, scope="function")):
    if kind not in ('sales','purchases'): raise HTTPException(404,'Unknown order type')
    return transition(db,user,kind,id,action)
@api.get('/inventory/stock')
def stock(user=Depends(current_user),db=Depends(db_session, scope="function")): allow(user,'inventory'); return [{**serial(p),'available':p.stock-p.reserved} for p in rows(db,Product,user)]
@api.get('/inventory/movements')
def movements(user=Depends(current_user),db=Depends(db_session, scope="function")): allow(user,'inventory'); return [{**serial(m),'product':scoped(db,Product,user,m.product_id).name} for m in rows(db,Movement,user)]
@api.get('/invoices')
def invoices(user=Depends(current_user),db=Depends(db_session, scope="function")):
    allow(user,'invoices'); return [{**serial(i),'party':scoped(db,Party,user,scoped(db,Order,user,i.order_id).party_id).name,'outstanding':str(i.total-i.paid)} for i in rows(db,Invoice,user)]
@api.get('/invoices/{id}/pdf')
def invoice_pdf(id:int,user=Depends(current_user),db=Depends(db_session, scope="function")):
    allow(user,'invoices'); i=scoped(db,Invoice,user,id); o=scoped(db,Order,user,i.order_id); p=scoped(db,Party,user,o.party_id); c=db.get(Company,user.company_id); b=io.BytesIO(); pdf=canvas.Canvas(b); w,h=pdf._pagesize
    def line(y,t,size=11): pdf.setFont('Helvetica',size); pdf.drawString(45,y,str(t)[:100])
    line(h-55,c.name,22); line(h-85,f'{"Sales invoice" if i.kind=="sales" else "Supplier bill"}  INV-{i.id:05}',16); line(h-110,f'Date: {i.created_at.date()}  |  {p.name}'); y=h-155
    for l in reversed(rows(db,OrderLine,user,OrderLine.order_id==o.id)):
        if y<100: pdf.showPage(); y=h-50
        line(y,f'{scoped(db,Product,user,l.product_id).name} | {l.quantity} x INR {l.unit_price} | Tax {l.tax_rate}%'); y-=22
    if y<150: pdf.showPage(); y=h-50
    line(y-15,f'Tax: INR {o.tax}'); line(y-40,f'Total: INR {i.total}',15); line(y-65,f'Paid: INR {i.paid} | Outstanding: INR {i.total-i.paid}'); line(y-90,'Portfolio demo - not a certified tax invoice',9); pdf.save(); b.seek(0); return StreamingResponse(b,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename=INV-{id:05}.pdf'})
@api.get('/payments')
def payments(user=Depends(current_user),db=Depends(db_session, scope="function")): allow(user,'payments'); return [serial(p) for p in rows(db,Payment,user)]
@api.post('/payments',status_code=201)
def pay(data:PaymentIn,user=Depends(current_user),db=Depends(db_session, scope="function")): return record_payment(db,user,data)
@api.get('/finance/journal')
def journal(user=Depends(current_user),db=Depends(db_session, scope="function")): allow(user,'finance'); return [serial(j) for j in rows(db,Journal,user)]
def summary(db,user):
    j=rows(db,Journal,user); inv=rows(db,Invoice,user); ps=rows(db,Product,user); orders=rows(db,Order,user); ar=sum((i.total-i.paid for i in inv if i.kind=='sales'),ZERO); ap=sum((i.total-i.paid for i in inv if i.kind=='purchases'),ZERO)
    accounts={}
    for l in j:
        a=accounts.setdefault(l.account,{'account':l.account,'debit':ZERO,'credit':ZERO}); a['debit']+=l.debit; a['credit']+=l.credit
    revenue=accounts.get('Sales revenue',{}).get('credit',ZERO); cogs=accounts.get('Cost of goods sold',{}).get('debit',ZERO)
    trend={}
    for l in j:
        if l.account in ('Sales revenue','Cost of goods sold'):
            key=l.created_at.strftime('%Y-%m-%d'); t=trend.setdefault(key,{'date':key,'revenue':ZERO,'cost':ZERO}); t['revenue' if l.account=='Sales revenue' else 'cost']+=l.credit if l.account=='Sales revenue' else l.debit
    cats={}
    for p in ps: cats[p.category]=cats.get(p.category,ZERO)+p.cost*p.stock
    return {'revenue':revenue,'cogs':cogs,'profit':revenue-cogs,'receivable':ar,'payable':ap,'stock_value':money(sum((p.cost*p.stock for p in ps),ZERO)),'sales_orders':sum(o.kind=='sales' for o in orders),'customers':len(rows(db,Party,user,Party.kind=='customers')),'employees':len(rows(db,Record,user,Record.module=='employees')),'low_stock':[{**serial(p),'available':p.stock-p.reserved} for p in ps if p.stock-p.reserved<=p.reorder],'recent_orders':[order_data(db,user,o) for o in orders[:6]],'trend':sorted(trend.values(),key=lambda t:t['date']),'categories':[{'name':k,'value':money(v)} for k,v in cats.items()],'accounts':[{'account':a['account'],'debit':max(a['debit']-a['credit'],ZERO),'credit':max(a['credit']-a['debit'],ZERO)} for a in accounts.values()],'activity':[serial(a) for a in rows(db,Audit,user)[:8]]}
@api.get('/dashboard/summary')
def dashboard(user=Depends(current_user),db=Depends(db_session, scope="function")):
    if user.role not in ('admin','auditor','finance'): return {'restricted':True,'role':user.role}
    return summary(db,user)
@api.get('/reports')
def reports(user=Depends(current_user),db=Depends(db_session, scope="function")): allow(user,'reports'); return summary(db,user)
@api.get('/audit-logs')
def logs(user=Depends(current_user),db=Depends(db_session, scope="function")): allow(user,'audit'); return [serial(a) for a in rows(db,Audit,user)]
@api.get('/registers/{module}')
def records(module:str,user=Depends(current_user),db=Depends(db_session, scope="function")):
    if module not in REGISTERS: raise HTTPException(404,'Unknown module')
    allow(user,module); return [serial(r) for r in rows(db,Record,user,Record.module==module)]
@api.post('/registers/{module}',status_code=201)
def new_record(module:str,data:RecordIn,user=Depends(current_user),db=Depends(db_session, scope="function")):
    if module not in REGISTERS: raise HTTPException(404,'Unknown module')
    allow(user,module,True); lock_company(db,user); r=Record(company_id=user.company_id,module=module,**data.model_dump()); db.add(r); db.flush(); audit(db,user,module,'Created record',r); return serial(r)
@api.patch('/registers/{module}/{id}')
def edit_record(module:str,id:int,data:RecordIn,user=Depends(current_user),db=Depends(db_session, scope="function")):
    if module not in REGISTERS: raise HTTPException(404,'Unknown module')
    allow(user,module,True); lock_company(db,user); r=scoped(db,Record,user,id)
    if r.module!=module: raise HTTPException(404,'Record not found')
    for k,v in data.model_dump().items(): setattr(r,k,v)
    audit(db,user,module,'Updated record',r); return serial(r)
@app.exception_handler(IntegrityError)
async def integrity_error(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=409,content={'detail':'A conflicting or duplicate record already exists'})
@api.post('/public/inquiries',status_code=201)
def inquiry(data:InquiryIn,db=Depends(db_session,scope='function')):
    if os.getenv('ENABLE_DEMO_INQUIRIES','true').lower()!='true': raise HTTPException(403,'Demo inquiries are disabled')
    row=Inquiry(**data.model_dump()); db.add(row); db.flush(); return {'id':row.id,'status':'saved'}
app.include_router(api)
