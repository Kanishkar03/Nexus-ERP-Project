from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select, inspect
from fastapi import HTTPException
from .models import *
from .security import allow, lock_company
ZERO=Decimal('0')
def money(n): return Decimal(n).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
def scoped(db, cls, user, id):
    obj=db.scalar(select(cls).where(cls.id==id,cls.company_id==user.company_id))
    if not obj: raise HTTPException(404,'Record not found')
    return obj
def rows(db,cls,user,*filters): return list(db.scalars(select(cls).where(cls.company_id==user.company_id,*filters).order_by(cls.id.desc())))
def serial(obj):
    return {c.key: (str(v) if isinstance(v,Decimal) else v.isoformat() if isinstance(v,datetime) else v) for c in inspect(obj).mapper.column_attrs if c.key!='password_hash' for v in [getattr(obj,c.key)]}
def audit(db,user,module,action,obj): db.add(Audit(company_id=user.company_id,actor=user.email,module=module,action=action,record_id=obj.id))
def post(db,user,ref,entries):
    if sum((money(d) for _,d,c in entries),ZERO)!=sum((money(c) for _,d,c in entries),ZERO): raise RuntimeError('Unbalanced journal')
    for account,debit,credit in entries:
        if debit or credit: db.add(Journal(company_id=user.company_id,reference=ref,account=account,debit=money(debit),credit=money(credit)))
def order_data(db,user,o):
    d=serial(o); d['party']=scoped(db,Party,user,o.party_id).name
    d['lines']=[{**serial(l),'product':scoped(db,Product,user,l.product_id).name} for l in rows(db,OrderLine,user,OrderLine.order_id==o.id)]
    return d
def create_order(db,user,kind,data):
    allow(user,kind,True); lock_company(db,user)
    party=scoped(db,Party,user,data.party_id)
    if party.kind!=('customers' if kind=='sales' else 'suppliers') or not party.active: raise HTTPException(422,'Choose an active customer or supplier')
    o=Order(company_id=user.company_id,kind=kind,party_id=party.id,status='Draft',total=ZERO,tax=ZERO); db.add(o); db.flush()
    seen=set()
    for line in data.lines:
        p=scoped(db,Product,user,line.product_id)
        if not p.active or p.id in seen: raise HTTPException(422,'Use each active product only once')
        seen.add(p.id); base=money(line.unit_price*line.quantity); tax=money(base*p.tax/100)
        o.total+=base+tax; o.tax+=tax
        db.add(OrderLine(company_id=user.company_id,order_id=o.id,product_id=p.id,quantity=line.quantity,unit_price=line.unit_price,tax_rate=p.tax))
    if o.total > Decimal('99999999999999.99'): raise HTTPException(422,'Order total exceeds supported limit')
    db.flush(); audit(db,user,kind,'Created order',o); return order_data(db,user,o)
def transition(db,user,kind,id,action):
    allow(user,kind,True); lock_company(db,user)
    o=scoped(db,Order,user,id)
    if o.kind!=kind: raise HTTPException(404,'Order not found')
    lines=rows(db,OrderLine,user,OrderLine.order_id==id)
    if action=='confirm' and o.status=='Draft':
        if kind=='sales':
            for l in lines:
                p=scoped(db,Product,user,l.product_id)
                if p.stock-p.reserved<l.quantity: raise HTTPException(409,f'Insufficient available stock: {p.name}')
                p.reserved+=l.quantity
        o.status='Confirmed'
    elif action=='cancel' and o.status in ('Draft','Confirmed'):
        if kind=='sales' and o.status=='Confirmed':
            for l in lines: scoped(db,Product,user,l.product_id).reserved-=l.quantity
        o.status='Cancelled'
    elif action==('dispatch' if kind=='sales' else 'receive') and o.status=='Confirmed':
        cost=ZERO
        for l in lines:
            p=scoped(db,Product,user,l.product_id)
            if kind=='sales':
                if p.reserved<l.quantity or p.stock<l.quantity: raise HTTPException(409,'Stock reservation missing')
                p.stock-=l.quantity; p.reserved-=l.quantity; cost+=money(p.cost*l.quantity); qty=-l.quantity
            else:
                qty=l.quantity; p.cost=((p.cost*p.stock+l.unit_price*qty)/(p.stock+qty)).quantize(Decimal('.0001'),rounding=ROUND_HALF_UP); p.stock+=qty
            db.add(Movement(company_id=user.company_id,product_id=p.id,order_id=o.id,quantity=qty,kind=action))
        inv=Invoice(company_id=user.company_id,order_id=o.id,kind=kind,total=o.total,paid=ZERO,status='Unpaid'); db.add(inv); db.flush(); ref=f'INV-{inv.id:05}'
        net=o.total-o.tax
        if kind=='sales':
            post(db,user,ref,[('Accounts receivable',o.total,0),('Sales revenue',0,net),('Output tax',0,o.tax),('Cost of goods sold',cost,0),('Inventory',0,cost)])
        else: post(db,user,ref,[('Inventory',net,0),('Input tax',o.tax,0),('Accounts payable',0,o.total)])
        o.status='Delivered' if kind=='sales' else 'Received'
    else: raise HTTPException(409,'Invalid order transition')
    db.flush(); audit(db,user,kind,action.title()+' order',o); return order_data(db,user,o)
def record_payment(db,user,data):
    allow(user,'payments',True); lock_company(db,user)
    inv=scoped(db,Invoice,user,data.invoice_id)
    if data.amount>inv.total-inv.paid: raise HTTPException(409,'Payment exceeds outstanding amount')
    if db.scalar(select(Payment).where(Payment.company_id==user.company_id,Payment.reference==data.reference)): raise HTTPException(409,'Duplicate payment reference')
    p=Payment(company_id=user.company_id,**data.model_dump()); db.add(p); db.flush(); inv.paid+=data.amount; inv.status='Paid' if inv.paid==inv.total else 'Partial'
    account='Cash' if data.method=='Cash' else 'Bank'; a=data.amount
    entries=[(account,a,0),('Accounts receivable',0,a)] if inv.kind=='sales' else [('Accounts payable',a,0),(account,0,a)]
    post(db,user,f'PAY-{p.id:05}',entries); audit(db,user,'payments','Recorded payment',p); return serial(p)
