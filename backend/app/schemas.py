from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class Login(Input):
    email: str=Field(min_length=3,max_length=160)
    password: str=Field(min_length=1,max_length=128)
class Register(Login):
    company: str=Field(min_length=2,max_length=160)
    name: str=Field(min_length=2,max_length=100)
    password: str=Field(min_length=10,max_length=128)
class NewUser(Login):
    name: str=Field(min_length=2,max_length=100)
    password: str=Field(min_length=10,max_length=128)
    role: Literal['admin','auditor','sales','purchase','inventory','finance','hr','employee']
class ProductIn(Input):
    name: str=Field(min_length=1,max_length=160)
    sku: str=Field(min_length=1,max_length=50)
    category: str=Field(min_length=1,max_length=80)
    price: Decimal=Field(ge=0,le=100000000,decimal_places=2)
    tax: Decimal=Field(default=Decimal("0"),ge=0,le=100,decimal_places=2)
    reorder: int=Field(default=10,ge=0,le=1000000)
class PartyIn(Input):
    name: str=Field(min_length=1,max_length=160)
    email: str=Field(default='',max_length=160)
    phone: str=Field(default='',max_length=50)
    gstin: str=Field(default='',max_length=30)
    address: str=Field(default='',max_length=500)
class LineIn(Input):
    product_id: int=Field(gt=0)
    quantity: int=Field(gt=0,le=1000000)
    unit_price: Decimal=Field(gt=0,le=100000000,decimal_places=2)
class OrderIn(Input):
    party_id: int=Field(gt=0)
    lines: list[LineIn]=Field(min_length=1,max_length=100)
class PaymentIn(Input):
    invoice_id: int=Field(gt=0)
    amount: Decimal=Field(gt=0,le=1000000000000,decimal_places=2)
    method: Literal['Bank transfer','Cash','UPI','Cheque','Card']
    reference: str=Field(min_length=1,max_length=100)
class RecordIn(Input):
    name: str=Field(min_length=1,max_length=160)
    status: str=Field(min_length=1,max_length=50)
    data: dict[str,str]=Field(default_factory=dict,max_length=20)
class SettingsIn(Input):
    name: str=Field(min_length=2,max_length=160)
    gstin: str=Field(default='',max_length=30)
    address: str=Field(default='',max_length=500)

class InquiryIn(Input):
    name: str=Field(min_length=1,max_length=100)
    email: str=Field(min_length=3,max_length=160,pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    phone: str=Field(default='',max_length=50)
    subject: str=Field(min_length=1,max_length=160)
    message: str=Field(min_length=5,max_length=2000)
