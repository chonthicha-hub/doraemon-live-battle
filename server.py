from flask import Flask,request,jsonify,send_from_directory
import json,time,secrets,threading,os,io,qrcode
from flask import send_file
app=Flask(__name__); Q=json.load(open('questions.json')); rooms={}; lock=threading.RLock()
@app.get('/')
def home(): return send_from_directory('.', 'index.html')
@app.get('/theme.css')
def css(): return send_from_directory('.', 'theme.css')
@app.get('/qr')
def qr():
 b=io.BytesIO(); qrcode.make(request.host_url+'?room='+request.args.get('room','')).save(b,format='PNG'); b.seek(0); return send_file(b,mimetype='image/png')
@app.post('/api')
def api():
 d=request.get_json(); a=d.get('action'); code=d.get('room'); token=d.get('token')
 with lock:
  if a=='create':
   code=secrets.token_hex(3).upper(); token=secrets.token_urlsafe(24); rooms[code]={'host':token,'teams':{},'i':0,'phase':'lobby','end':0}; return jsonify(room=code,token=token)
  r=rooms.get(code)
  if not r:return jsonify(error='ไม่พบห้อง'),404
  host=token==r['host']; teams=r['teams']; i=r['i']; phase=r['phase']; q=Q[i]
  if a=='join':
   if phase!='lobby' or len(teams)>=8:return jsonify(error='ห้องเต็มหรือเริ่มเกมแล้ว'),400
   name=str(d.get('name','')).strip()[:40]
   if not name or any(t['name']==name for t in teams.values()):return jsonify(error='กรุณาใช้ชื่อทีมไม่ซ้ำ'),400
   token=secrets.token_urlsafe(24); teams[token]={'name':name,'score':0,'answer':0,'gain':0}; return jsonify(token=token,room=code)
  if not host and token not in teams:return jsonify(error='กรุณาเข้าห้องใหม่'),403
  if a=='answer':
   n=d.get('answer'); t=teams.get(token)
   if not t or phase!='play' or time.time()>=r['end'] or d.get('i')!=i or t['answer'] or n not in range(1,6):return jsonify(error='ส่งคำตอบไม่ได้'),400
   t['answer']=n
  if a in ('start','reveal','next'):
   if not host:return jsonify(error='เฉพาะครู'),403
   if a=='start' and phase=='lobby' and len(teams)>=2:r.update(phase='play',end=time.time()+90)
   if a=='reveal' and phase=='play':
    r['phase']='reveal'
    for t in teams.values():t['gain']=(200 if i==15 else 100) if t['answer']==q['a'] else 0;t['score']+=t['gain']
   if a=='next' and phase=='reveal':
    if i==15:r['phase']='finish'
    else:
     r.update(i=i+1,phase='play',end=time.time()+(120 if i==14 else 90))
     for t in teams.values():t.update(answer=0,gain=0)
  i=r['i']; phase=r['phase']; q=Q[i]; reveal=phase in ('reveal','finish'); own=teams.get(token,{})
  return jsonify(i=i,phase=phase,remaining=max(0,int(r['end']-time.time()+.999)),teams=[{'name':t['name'],'score':t['score'],'sent':bool(t['answer']),'gain':t['gain'] if reveal else 0} for t in teams.values()],own=own.get('answer',0),question={k:v for k,v in q.items() if reveal or k not in ('a','e')})
if __name__=='__main__':app.run(host='0.0.0.0',port=int(os.getenv('PORT',8080)),threaded=True)
