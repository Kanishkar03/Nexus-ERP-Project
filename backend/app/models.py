from datetime import datetime, timezone
from sqlalchemy import String, Integer, ForeignKey, DateTime, Numeric, JSON, Boolean, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base
from decimal import Decimal

def now(): return datetime.now(timezone.utc)
class Ident:
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
class Company(Ident, Base):
    __tablename__='companies'
    name: Mapped[str]=mapped_column(String(160))
    email: Mapped[str]=mapped_column(String(160), unique=True)
    settings: Mapped[dict]=mapped_column(JSON, default=dict)
class Tenant(Ident):
    company_id: Mapped[int]=mapped_column(ForeignKey('companies.id'), index=True)
class User(Tenant, Base):
    __tablename__='users'
    email: Mapped[str]=mapped_column(String(160), unique=True)
    name: Mapped[str]=mapped_column(String(100))
    password_hash: Mapped[str]=mapped_column(String(255))
    role: Mapped[str]=mapped_column(String(30), default='admin')
    active: Mapped[bool]=mapped_column(Boolean, default=True)
class Product(Tenant, Base):
    __tablename__='products'
    __table_args__=(UniqueConstraint('company_id','sku'), CheckConstraint('stock >= 0 AND reserved >= 0 AND reserved <= stock'),)
    name: Mapped[str]=mapped_column(String(160))
    sku: Mapped[str]=mapped_column(String(50))
    category: Mapped[str]=mapped_column(String(80))
    cost: Mapped[Decimal]=mapped_column(Numeric(18,4), default=0)
    price: Mapped[Decimal]=mapped_column(Numeric(16,2))
    tax: Mapped[Decimal]=mapped_column(Numeric(5,2), default=0)
    stock: Mapped[int]=mapped_column(Integer, default=0)
    reserved: Mapped[int]=mapped_column(Integer, default=0)
    reorder: Mapped[int]=mapped_column(Integer, default=10)
    active: Mapped[bool]=mapped_column(Boolean, default=True)
class Party(Tenant, Base):
    __tablename__='parties'
    kind: Mapped[str]=mapped_column(String(20))
    name: Mapped[str]=mapped_column(String(160))
    email: Mapped[str]=mapped_column(String(160), default='')
    phone: Mapped[str]=mapped_column(String(50), default='')
    gstin: Mapped[str]=mapped_column(String(30), default='')
    address: Mapped[str]=mapped_column(String(500), default='')
    active: Mapped[bool]=mapped_column(Boolean, default=True)
class Order(Tenant, Base):
    __tablename__='orders'
    kind: Mapped[str]=mapped_column(String(20))
    party_id: Mapped[int]=mapped_column(ForeignKey('parties.id'))
    status: Mapped[str]=mapped_column(String(30), default='Draft')
    total: Mapped[Decimal]=mapped_column(Numeric(16,2), default=0)
    tax: Mapped[Decimal]=mapped_column(Numeric(16,2), default=0)
class OrderLine(Tenant, Base):
    __tablename__='order_lines'
    order_id: Mapped[int]=mapped_column(ForeignKey('orders.id'), index=True)
    product_id: Mapped[int]=mapped_column(ForeignKey('products.id'))
    quantity: Mapped[int]=mapped_column(Integer)
    unit_price: Mapped[Decimal]=mapped_column(Numeric(16,2))
    tax_rate: Mapped[Decimal]=mapped_column(Numeric(5,2))
class Invoice(Tenant, Base):
    __tablename__='invoices'
    order_id: Mapped[int]=mapped_column(ForeignKey('orders.id'), unique=True)
    kind: Mapped[str]=mapped_column(String(20))
    total: Mapped[Decimal]=mapped_column(Numeric(16,2))
    paid: Mapped[Decimal]=mapped_column(Numeric(16,2), default=0)
    status: Mapped[str]=mapped_column(String(30), default='Unpaid')
class Payment(Tenant, Base):
    __tablename__='payments'
    __table_args__=(UniqueConstraint('company_id','reference'),)
    invoice_id: Mapped[int]=mapped_column(ForeignKey('invoices.id'))
    amount: Mapped[Decimal]=mapped_column(Numeric(16,2))
    method: Mapped[str]=mapped_column(String(30))
    reference: Mapped[str]=mapped_column(String(100))
class Movement(Tenant, Base):
    __tablename__='stock_movements'
    product_id: Mapped[int]=mapped_column(ForeignKey('products.id'))
    order_id: Mapped[int]=mapped_column(ForeignKey('orders.id'))
    quantity: Mapped[int]=mapped_column(Integer)
    kind: Mapped[str]=mapped_column(String(30))
class Journal(Tenant, Base):
    __tablename__='journal_lines'
    reference: Mapped[str]=mapped_column(String(80))
    account: Mapped[str]=mapped_column(String(80))
    debit: Mapped[Decimal]=mapped_column(Numeric(16,2), default=0)
    credit: Mapped[Decimal]=mapped_column(Numeric(16,2), default=0)
class Audit(Tenant, Base):
    __tablename__='audit_logs'
    actor: Mapped[str]=mapped_column(String(160))
    action: Mapped[str]=mapped_column(String(160))
    module: Mapped[str]=mapped_column(String(50))
    record_id: Mapped[int]=mapped_column(Integer)
class Record(Tenant, Base):
    """Lightweight registers for extension modules; promote to dedicated tables as rules grow."""
    __tablename__='module_records'
    module: Mapped[str]=mapped_column(String(50), index=True)
    name: Mapped[str]=mapped_column(String(160))
    status: Mapped[str]=mapped_column(String(50))
    data: Mapped[dict]=mapped_column(JSON, default=dict)

class Inquiry(Ident, Base):
    __tablename__='demo_inquiries'
    name: Mapped[str]=mapped_column(String(100))
    email: Mapped[str]=mapped_column(String(160))
    phone: Mapped[str]=mapped_column(String(50), default='')
    subject: Mapped[str]=mapped_column(String(160))
    message: Mapped[str]=mapped_column(String(2000))
