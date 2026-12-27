import os, html, secrets, datetime
from decimal import Decimal
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, Form, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response, FileResponse
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Date, Numeric, ForeignKey, LargeBinary, select, func, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from passlib.context import CryptContext

url=os.getenv('DATABASE_URL','sqlite:///./demo.db').replace('postgres://','postgresql+psycopg://',1).replace('postgresql://','postgresql+psycopg://',1)
engine=create_engine(url,connect_args={'check_same_thread':False} if url.startswith('sqlite') else {},pool_pre_ping=True)
DB=sessionmaker(bind=engine); Base=declarative_base(); crypt=CryptContext(schemes=['bcrypt'],deprecated='auto')
class User(Base):
 __tablename__='users'; id=Column(Integer,primary_key=True); username=Column(String,unique=True); password=Column(String); role=Column(String)
class Student(Base):
 __tablename__='students'; id=Column(Integer,primary_key=True); admission=Column(String,unique=True); name=Column(String); grade=Column(String); guardian=Column(String); phone=Column(String); session=Column(String)
 dob=Column(Date); gender=Column(String); blood_group=Column(String); section=Column(String); admission_date=Column(Date); father=Column(String); father_occupation=Column(String); father_mobile=Column(String); mother=Column(String); mother_occupation=Column(String); mother_mobile=Column(String); guardian_relation=Column(String); village=Column(String); post_office=Column(String); police_station=Column(String); district=Column(String); state=Column(String); pin=Column(String); previous_school=Column(String); previous_class=Column(String); tc_details=Column(String); photo=Column(LargeBinary); photo_type=Column(String)
class Payment(Base):
 __tablename__='payments'; id=Column(Integer,primary_key=True); student_id=Column(Integer,ForeignKey('students.id')); amount=Column(Numeric(12,2)); date=Column(Date); method=Column(String); month=Column(String); receipt=Column(String,unique=True)
@asynccontextmanager
async def lifespan(app):
 Base.metadata.create_all(engine)
 # Additive migration only: preserve existing students and payments.
 cols={x['name'] for x in inspect(engine).get_columns('students')}
 with engine.begin() as conn:
  for c in Student.__table__.columns:
   if c.name not in cols:
    kind='BYTEA' if isinstance(c.type,LargeBinary) and engine.dialect.name=='postgresql' else ('BLOB' if isinstance(c.type,LargeBinary) else ('DATE' if isinstance(c.type,Date) else 'VARCHAR'))
    conn.execute(text(f'ALTER TABLE students ADD COLUMN {c.name} {kind}'))
 with DB() as db:
  if not db.scalar(select(User.id).limit(1)):
   password=os.getenv('INITIAL_ADMIN_PASSWORD','')
   if len(password)>=12: db.add(User(username='admin',password=crypt.hash(password),role='admin')); db.commit()
 yield
app=FastAPI(lifespan=lifespan)
secret=os.getenv('SESSION_SECRET')
if not secret: raise RuntimeError('SESSION_SECRET must be set in Render environment')
app.add_middleware(SessionMiddleware,secret_key=secret,https_only=os.getenv('COOKIE_HTTPS','0')=='1',same_site='lax')
def e(s): return html.escape(str(s or ''))
CSS='''*{box-sizing:border-box}body{margin:0;font:15px Arial;background:#edf3f9;color:#163451}header{background:#133c68;color:white;padding:17px 25px;display:flex;align-items:center;gap:18px}header img{height:64px;width:64px;object-fit:contain;background:white;border-radius:50%;padding:4px}.layout{display:flex;min-height:85vh}aside{background:#153e69;width:230px;padding:22px 12px}aside a{display:block;color:white;text-decoration:none;padding:13px;border-radius:7px}aside a:hover{background:#2b679a}main{flex:1;max-width:1180px;margin:24px auto;padding:0 20px}.card{background:white;border-radius:12px;padding:22px;margin:0 0 20px;box-shadow:0 3px 14px #173b6012}.stats{display:flex;gap:16px;flex-wrap:wrap}.stat{flex:1;min-width:180px;background:#e8f3fa;padding:20px;border-radius:10px;font-size:20px;font-weight:bold}.stat small{display:block;font-size:13px;font-weight:normal;color:#456}h2{margin-top:0}h3{color:#165d90;border-bottom:1px solid #dde;padding-bottom:8px}form.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}label{display:block;font-size:13px;color:#456}input,select{display:block;width:100%;padding:11px;border:1px solid #b9c8d7;border-radius:6px;margin-top:5px}button,.btn{background:#1373a8;color:white;border:0;border-radius:6px;padding:12px 18px;cursor:pointer;text-decoration:none;display:inline-block}table{width:100%;border-collapse:collapse}th,td{border-bottom:1px solid #ddd;padding:10px;text-align:left}th{background:#edf5fc}.wide{grid-column:1/-1}.photo{width:115px;height:140px;object-fit:cover;border:1px solid #ccd}.muted{color:#687e91}@media print{header,aside,.noprint,button{display:none!important}body{background:white}main{margin:0;max-width:none}.card{box-shadow:none;padding:5px}.layout{display:block}}'''
def page(title,body,logged=True):
 nav='<aside class="noprint"><a href="/">Dashboard</a><a href="/students">Student Admission</a><a href="/payments">Fees & Receipts</a><a href="/logout">Logout</a></aside>' if logged else ''
 return HTMLResponse(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | DSP SMART SCHOOL</title><style>{CSS}</style><header><img src="/logo" alt="DPS logo"><div><b>DIVINE PUBLIC SCHOOL & JUNIOR COLLEGE</b><br><small>Bhatthi Chowk, Bhagwanpur Road, Samastipur-848302, Bihar</small><br>DSP SMART SCHOOL | CLOUD TEST BUILD</div></header><div class="layout">{nav}<main><h2>{e(title)}</h2>{body}</main></div></html>')
def current(req):
 uid=req.session.get('uid')
 with DB() as db:
  u=db.get(User,uid) if uid else None
  return (u.id,u.username,u.role) if u else None
def auth(req,role=None):
 u=current(req)
 if not u: raise HTTPException(401,'Please log in')
 if role and u[2]!=role: raise HTTPException(403,'Admin access required')
 return u
@app.get('/logo')
def logo(): return FileResponse(Path(__file__).with_name('logo.jpeg'),media_type='image/jpeg')
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/login')
def login(): return page('Secure Login','<div class="card"><form method="post" class="grid"><label>Username<input name="username" required></label><label>Password<input type="password" name="password" required></label><div class="wide"><button>Login</button></div></form></div>',False)
@app.post('/login')
def signin(req:Request,username:str=Form(...),password:str=Form(...)):
 with DB() as db:
  u=db.scalar(select(User).where(User.username==username))
  if not u or not crypt.verify(password,u.password): return page('Login failed','<div class="card">Invalid login. <a href="/login">Try again</a></div>',False)
  req.session.clear(); req.session['uid']=u.id
 return RedirectResponse('/',303)
@app.get('/logout')
def logout(req:Request): req.session.clear(); return RedirectResponse('/login',303)
@app.get('/')
def dashboard(req:Request):
 u=current(req)
 if not u: return RedirectResponse('/login',303)
 with DB() as db:
  count=db.scalar(select(func.count(Student.id))); paid=db.scalar(select(func.coalesce(func.sum(Payment.amount),0))); payments=db.scalar(select(func.count(Payment.id)))
 return page('Dashboard',f'<div class="stats"><div class="stat"><small>Total Students</small>{count}</div><div class="stat"><small>Fee Collection</small>₹{paid}</div><div class="stat"><small>Payments</small>{payments}</div></div><div class="card">Welcome, {e(u[1])} ({e(u[2])}).<p class="muted">Demo only. Pending fee totals require a fee structure module. Do not enter real student information.</p></div>')
FIELDS=[('admission','Admission Number','text'),('name','Student Full Name','text'),('grade','Class','text'),('section','Section','text'),('session','Academic Session','text'),('admission_date','Admission Date','date'),('dob','Date of Birth','date'),('gender','Gender','text'),('blood_group','Blood Group','text'),('father','Father Name','text'),('father_occupation','Father Occupation','text'),('father_mobile','Father Mobile','text'),('mother','Mother Name','text'),('mother_occupation','Mother Occupation','text'),('mother_mobile','Mother Mobile','text'),('guardian','Guardian Name','text'),('guardian_relation','Guardian Relationship','text'),('phone','Guardian Mobile','text'),('village','Village / Address','text'),('post_office','Post Office','text'),('police_station','Police Station','text'),('district','District','text'),('state','State','text'),('pin','PIN Code','text'),('previous_school','Previous School','text'),('previous_class','Previous Class','text'),('tc_details','Transfer Certificate Details','text')]
def form(student=None):
 def field(key,label,typ):
  val=getattr(student,key,None) if student else None
  if isinstance(val,datetime.date): val=val.isoformat()
  return f'<label>{e(label)}<input type="{typ}" name="{key}" value="{e(val)}" {"required" if key in ("admission","name","grade","session") else ""}></label>'
 sections=[('Admission & Student Details',FIELDS[:9]),('Parents & Guardian',FIELDS[9:18]),('Address',FIELDS[18:24]),('Previous Academic Details',FIELDS[24:])]
 body=''
 for title,fields in sections: body+=f'<h3 class="wide">{title}</h3>'+''.join(field(*x) for x in fields)
 body+='<h3 class="wide">Student Photo Only</h3><label>Photo (JPG / PNG, maximum 2 MB)<input type="file" name="photo" accept="image/jpeg,image/png"></label>'
 return f'<form class="grid card" method="post" enctype="multipart/form-data">{body}<div class="wide"><button>Save Admission</button></div></form>'
@app.get('/students')
def students(req:Request,q:str=''):
 u=auth(req)
 with DB() as db:
  rows=db.scalars(select(Student).order_by(Student.id.desc())).all()
  rows=[s for s in rows if q.lower() in (s.name+' '+s.admission+' '+s.grade).lower()]
  trs=''.join(f'<tr><td>{e(s.admission)}</td><td>{e(s.name)}</td><td>{e(s.grade)}</td><td><a href="/students/{s.id}">View / Print</a> {f"<a href=/students/{s.id}/edit>Edit</a>" if u[2]=="admin" else ""}</td></tr>' for s in rows)
 return page('Student Management',f'<div class="card"><form class="noprint"><input name="q" placeholder="Search name / admission / class" value="{e(q)}"><button>Search</button></form>{"<a class=btn href=/students/new>+ New Admission</a>" if u[2]=="admin" else ""}<table><tr><th>Admission No.</th><th>Student</th><th>Class</th><th>Action</th></tr>{trs}</table></div>')
@app.get('/students/new')
def new(req:Request): auth(req,'admin'); return page('New Student Admission',form())
@app.get('/students/{sid}/edit')
def edit(req:Request,sid:int):
 auth(req,'admin')
 with DB() as db:
  s=db.get(Student,sid)
  if not s: raise HTTPException(404)
  body=form(s).replace('method="post"',f'action="/students/{sid}/edit" method="post"',1)
 return page('Edit Admission',body)
async def save_student(req:Request,student=None):
 data=await req.form()
 photo=data.get('photo'); raw=None; mime=None
 if photo and getattr(photo,'filename',''):
  raw=await photo.read(2*1024*1024+1)
  if len(raw)>2*1024*1024: raise HTTPException(413,'Photo exceeds 2 MB')
  mime=photo.content_type
  if mime not in ('image/jpeg','image/png') or not (raw.startswith(b'\xff\xd8\xff') if mime=='image/jpeg' else raw.startswith(b'\x89PNG\r\n\x1a\n')): raise HTTPException(400,'Use a valid JPG or PNG photo')
 for key,_,typ in FIELDS:
  val=str(data.get(key,'')).strip()[:250]
  if typ=='date': val=datetime.date.fromisoformat(val) if val else None
  setattr(student,key,val)
 if raw: student.photo=raw; student.photo_type=mime
 return student
@app.post('/students/new')
async def add(req:Request):
 auth(req,'admin')
 with DB() as db:
  s=await save_student(req,Student())
  if db.scalar(select(Student.id).where(Student.admission==s.admission)): raise HTTPException(409,'Admission number exists')
  db.add(s); db.commit(); sid=s.id
 return RedirectResponse(f'/students/{sid}',303)
@app.post('/students/{sid}/edit')
async def update(req:Request,sid:int):
 auth(req,'admin')
 with DB() as db:
  s=db.get(Student,sid)
  if not s: raise HTTPException(404)
  await save_student(req,s); db.commit()
 return RedirectResponse(f'/students/{sid}',303)
@app.get('/students/{sid}/photo')
def photo(req:Request,sid:int):
 auth(req)
 with DB() as db:
  s=db.get(Student,sid)
  if not s or not s.photo: raise HTTPException(404)
  return Response(content=s.photo,media_type=s.photo_type or 'image/jpeg',headers={'Cache-Control':'private, no-store'})
@app.get('/students/{sid}')
def profile(req:Request,sid:int):
 auth(req)
 with DB() as db:
  s=db.get(Student,sid)
  if not s: raise HTTPException(404)
  details=''.join(f'<tr><th>{e(label)}</th><td>{e(getattr(s,key,None))}</td></tr>' for key,label,_ in FIELDS)
  pic=f'<img class="photo" src="/students/{sid}/photo" alt="Student photo">' if s.photo else '<span>No photo uploaded</span>'
 return page('Student Admission Form',f'<div class="card">{pic}<table>{details}</table><p class="noprint"><button onclick="window.print()">Print Admission Form</button> <a href="/students/{sid}/edit">Edit</a></p></div>')
@app.get('/payments')
def payments(req:Request):
 auth(req)
 with DB() as db:
  students=db.scalars(select(Student).order_by(Student.name)).all(); pays=db.execute(select(Payment,Student).join(Student).order_by(Payment.id.desc())).all()
  opts=''.join(f'<option value="{s.id}">{e(s.admission)} - {e(s.name)}</option>' for s in students)
  rows=''.join(f'<tr><td>{e(p.receipt)}</td><td>{e(s.name)}</td><td>₹{p.amount}</td><td>{e(p.date)}</td><td><a href="/receipt/{p.id}">Print</a></td></tr>' for p,s in pays)
 return page('Fees & Receipts',f'<div class="card"><h3>Record Payment</h3><form class="grid" method="post"><label>Student<select name="student_id" required>{opts}</select></label><label>Amount Paid<input type="number" min="0.01" step="0.01" name="amount" required></label><label>Fee Month<input name="month" required></label><label>Payment Method<select name="method"><option>Cash</option><option>UPI</option><option>Bank Transfer</option><option>Cheque</option><option>Card</option><option>Other</option></select></label><div class="wide"><button>Record Payment & Generate Receipt</button></div></form></div><div class="card"><h3>Payment History</h3><table><tr><th>Receipt</th><th>Student</th><th>Paid</th><th>Date</th><th>Print</th></tr>{rows}</table></div>')
@app.post('/payments')
def pay(req:Request,student_id:int=Form(...),amount:Decimal=Form(...),month:str=Form(...),method:str=Form(...)):
 auth(req)
 if not amount.is_finite() or amount<=0: raise HTTPException(400,'Invalid amount')
 with DB() as db:
  if not db.get(Student,student_id): raise HTTPException(404)
  p=Payment(student_id=student_id,amount=amount,date=datetime.date.today(),month=month[:80],method=method[:80],receipt='DPS-'+secrets.token_hex(8).upper())
  db.add(p); db.commit(); pid=p.id
 return RedirectResponse(f'/receipt/{pid}',303)
@app.get('/receipt/{pid}')
def receipt(req:Request,pid:int):
 auth(req)
 with DB() as db:
  p=db.get(Payment,pid)
  if not p: raise HTTPException(404)
  s=db.get(Student,p.student_id)
  fields=[('Receipt Number',p.receipt),('Date',p.date),('Admission Number',s.admission),('Student Name',s.name),('Class',s.grade),('Academic Session',s.session),('Fee Month',p.month),('Payment Method',p.method)]
  rows=''.join(f'<tr><th>{e(k)}</th><td>{e(v)}</td></tr>' for k,v in fields)
 return page('Fee Receipt',f'<div class="card" style="max-width:650px"><h3>FEE RECEIPT</h3><table>{rows}</table><h2>Amount Paid: ₹{p.amount}</h2><p>Authorized Signature: __________________</p><p class="muted">Balance not shown: fee schedule is not configured.</p><button class="noprint" onclick="window.print()">Print / Save PDF</button></div>')
