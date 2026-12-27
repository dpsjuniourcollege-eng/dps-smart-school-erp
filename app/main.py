import os, secrets, datetime, html
from contextlib import asynccontextmanager
from fastapi import FastAPI, Form, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Date, Numeric, ForeignKey, select, func
from sqlalchemy.orm import declarative_base, sessionmaker
from passlib.context import CryptContext

url=os.getenv('DATABASE_URL','sqlite:///./demo.db').replace('postgres://','postgresql+psycopg://',1).replace('postgresql://','postgresql+psycopg://',1)
engine=create_engine(url,connect_args={'check_same_thread':False} if url.startswith('sqlite') else {},pool_pre_ping=True)
Session=sessionmaker(bind=engine)
Base=declarative_base(); pwd=CryptContext(schemes=['bcrypt'],deprecated='auto')
class User(Base):
 __tablename__='users'; id=Column(Integer,primary_key=True); username=Column(String,unique=True); password=Column(String); role=Column(String)
class Student(Base):
 __tablename__='students'; id=Column(Integer,primary_key=True); admission=Column(String,unique=True); name=Column(String); grade=Column(String); guardian=Column(String); phone=Column(String); session=Column(String)
class Payment(Base):
 __tablename__='payments'; id=Column(Integer,primary_key=True); student_id=Column(Integer,ForeignKey('students.id')); amount=Column(Numeric(12,2)); date=Column(Date); method=Column(String); month=Column(String); receipt=Column(String,unique=True)
@asynccontextmanager
async def lifespan(app):
 Base.metadata.create_all(engine)
 with Session() as db:
  if not db.scalar(select(User.id).limit(1)):
   admin=os.getenv('INITIAL_ADMIN_PASSWORD')
   if admin and len(admin)>=12:
    db.add(User(username='admin',password=pwd.hash(admin),role='admin')); db.commit()
 yield
app=FastAPI(lifespan=lifespan)
secret=os.getenv('SESSION_SECRET')
if not secret: raise RuntimeError('Set SESSION_SECRET environment variable (32+ random characters)')
app.add_middleware(SessionMiddleware,secret_key=secret,https_only=os.getenv('COOKIE_HTTPS','0')=='1',same_site='lax')
def esc(v): return html.escape(str(v or ''))
def page(title,body): return HTMLResponse(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><style>body{{font:16px Arial;background:#f2f6fb;color:#16304c;margin:0}}header{{background:#123c6a;color:white;padding:20px}}main{{max-width:900px;margin:25px auto;background:white;padding:24px;border-radius:12px}}input,select,button{{padding:10px;margin:6px;border:1px solid #aab;border-radius:5px}}button{{background:#1768aa;color:white;cursor:pointer}}table{{border-collapse:collapse;width:100%}}td,th{{padding:9px;border-bottom:1px solid #ddd;text-align:left}}a{{margin-right:12px}}@media print{{.no-print{{display:none}}main{{margin:0}}}}</style><header><b>DIVINE PUBLIC SCHOOL & JUNIOR COLLEGE</b><br>DSP SMART SCHOOL | DEMO ONLY</header><main><h2>{esc(title)}</h2>{body}</main></html>''')
def who(req):
 uid=req.session.get('uid')
 if not uid: return None
 with Session() as db:
  u=db.get(User,uid)
  return (u.id,u.role,u.username) if u else None
def require(req,role=None):
 u=who(req)
 if not u: raise HTTPException(401,'Login required')
 if role and u[1]!=role: raise HTTPException(403,'Admin only')
 return u
def nav(): return '<div class="no-print"><a href="/">Dashboard</a><a href="/students">Students</a><a href="/payments">Fees & Receipts</a><a href="/logout">Logout</a></div><hr>'
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/login')
def login(): return page('Login','<form method="post"><input name="username" placeholder="Username" required><input name="password" type="password" placeholder="Password" required><button>Login</button></form>')
@app.post('/login')
def login_post(req:Request,username:str=Form(...),password:str=Form(...)):
 with Session() as db:
  u=db.scalar(select(User).where(User.username==username))
  if not u or not pwd.verify(password,u.password): return page('Login failed','Invalid credentials. <a href="/login">Try again</a>')
  req.session.clear(); req.session['uid']=u.id
 return RedirectResponse('/',303)
@app.get('/logout')
def logout(req:Request): req.session.clear(); return RedirectResponse('/login',303)
@app.get('/')
def home(req:Request):
 u=who(req)
 if not u: return RedirectResponse('/login')
 with Session() as db:
  n=db.scalar(select(func.count(Student.id))); total=db.scalar(select(func.coalesce(func.sum(Payment.amount),0)))
 return page('Dashboard',nav()+f'<p>Signed in as {esc(u[2])} ({esc(u[1])})</p><p>Students: <b>{n}</b> | Collected: <b>INR {total}</b></p><p>Demo: use fictitious data only. This is not a production accounting system.</p>')
@app.get('/students')
def students(req:Request):
 u=require(req)
 with Session() as db: rows=db.scalars(select(Student).order_by(Student.id.desc())).all(); listing=''.join(f'<tr><td>{esc(s.admission)}</td><td>{esc(s.name)}</td><td>{esc(s.grade)}</td><td>{esc(s.session)}</td></tr>' for s in rows)
 form=''
 if u[1]=='admin': form='''<h3>New admission</h3><form method="post"><input name="admission" placeholder="Admission number" required><input name="name" placeholder="Student name" required><input name="grade" placeholder="Class" required><input name="guardian" placeholder="Guardian"><input name="phone" placeholder="Phone"><input name="session" placeholder="Academic session" required><button>Add student</button></form>'''
 return page('Students',nav()+form+f'<table><tr><th>Admission</th><th>Name</th><th>Class</th><th>Session</th></tr>{listing}</table>')
@app.post('/students')
def add_student(req:Request,admission:str=Form(...),name:str=Form(...),grade:str=Form(...),guardian:str=Form(''),phone:str=Form(''),session:str=Form(...)):
 require(req,'admin')
 with Session() as db:
  if db.scalar(select(Student.id).where(Student.admission==admission)): raise HTTPException(409,'Admission number exists')
  db.add(Student(admission=admission,name=name,grade=grade,guardian=guardian,phone=phone,session=session)); db.commit()
 return RedirectResponse('/students',303)
@app.get('/payments')
def payments(req:Request):
 require(req)
 with Session() as db:
  students=db.scalars(select(Student).order_by(Student.name)).all(); pays=db.execute(select(Payment,Student).join(Student).order_by(Payment.id.desc())).all()
 options=''.join(f'<option value="{s.id}">{esc(s.admission)} - {esc(s.name)}</option>' for s in students)
 rows=''.join(f'<tr><td>{esc(p.receipt)}</td><td>{esc(s.name)}</td><td>{p.amount}</td><td>{esc(p.date)}</td><td><a href="/receipt/{p.id}">Print</a></td></tr>' for p,s in pays)
 form=f'''<h3>Record fee payment</h3><form method="post"><select name="student_id" required>{options}</select><input name="amount" type="number" min="0.01" step="0.01" placeholder="Amount INR" required><input name="month" placeholder="Fee month" required><select name="method"><option>Cash</option><option>UPI</option><option>Bank Transfer</option><option>Cheque</option><option>Card</option><option>Other</option></select><button>Save & Generate Receipt</button></form>'''
 return page('Fee Collection',nav()+form+f'<table><tr><th>Receipt</th><th>Student</th><th>Paid</th><th>Date</th><th>Print</th></tr>{rows}</table>')
@app.post('/payments')
def pay(req:Request,student_id:int=Form(...),amount:float=Form(...),month:str=Form(...),method:str=Form(...)):
 require(req)
 if amount<=0: raise HTTPException(400,'Invalid amount')
 with Session() as db:
  if not db.get(Student,student_id): raise HTTPException(404,'Student not found')
  token='DPS-'+secrets.token_hex(7).upper()
  p=Payment(student_id=student_id,amount=round(amount,2),date=datetime.date.today(),month=month,method=method,receipt=token)
  db.add(p); db.commit(); pid=p.id
 return RedirectResponse(f'/receipt/{pid}',303)
@app.get('/receipt/{pid}')
def receipt(req:Request,pid:int):
 require(req)
 with Session() as db:
  p=db.get(Payment,pid)
  if not p: raise HTTPException(404)
  s=db.get(Student,p.student_id)
  body=f'''<h3>FEE RECEIPT</h3><p>Receipt No: {esc(p.receipt)}<br>Date: {esc(p.date)}<br>Student: {esc(s.name)}<br>Admission: {esc(s.admission)}<br>Class: {esc(s.grade)}<br>Academic Session: {esc(s.session)}<br>Fee Month: {esc(p.month)}<br>Method: {esc(p.method)}</p><h2>Amount Paid: INR {p.amount}</h2><p>Authorized Signature: __________________</p><button class="no-print" onclick="window.print()">Print / Save PDF</button>'''
 return page('Printable Fee Receipt',body)
