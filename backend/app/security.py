import os, secrets, time
from datetime import datetime, timedelta, timezone
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from .db import db_session
from .models import User, Company
SECRET=os.getenv('JWT_SECRET') or secrets.token_urlsafe(48)
ph=PasswordHasher()
oauth=HTTPBearer(auto_error=False)
ROLES={'admin':{'*'},'auditor':{'read'},'sales':{'customers','sales','crm'},'purchase':{'suppliers','purchases'},'inventory':{'products','inventory','warehouse','purchases','sales'},'finance':{'invoices','payments','finance','reports','approvals'},'hr':{'employees','attendance','leave','payroll','approvals'},'employee':{'projects','tasks','support'}}
def password_hash(value): return ph.hash(value)
def verify(value, hashed):
    try: return ph.verify(hashed,value)
    except (VerificationError, InvalidHashError): return False
def token(user):
    return jwt.encode({'sub':str(user.id),'exp':datetime.now(timezone.utc)+timedelta(hours=2)},SECRET,algorithm='HS256')
def current_user(raw: HTTPAuthorizationCredentials | None = Depends(oauth),db=Depends(db_session, scope="function")):
    if raw is None: raise HTTPException(401,'Authentication required')
    try: uid=int(jwt.decode(raw.credentials,SECRET,algorithms=['HS256'])['sub'])
    except (jwt.InvalidTokenError, KeyError, ValueError): raise HTTPException(401,'Invalid or expired session')
    user=db.get(User,uid)
    if not user or not user.active: raise HTTPException(401,'Inactive account')
    return user
def allow(user,module,write=False):
    permissions=ROLES.get(user.role,set())
    if '*' in permissions or (not write and 'read' in permissions) or module in permissions: return
    raise HTTPException(403,'You do not have permission for this operation')
def lock_company(db,user):
    return db.scalar(select(Company).where(Company.id==user.company_id).with_for_update())
