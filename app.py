from flask import Flask, render_template, request, jsonify
from datetime import date, timedelta
from werkzeug.exceptions import HTTPException
import requests
from database import get_supabase
from ai_generator import generate_plan, MODEL, URL
app = Flask(__name__)
TABLES = {'history':'study_plans','saved':'saved_study_plans','tracking':'study_progress'}
def user():
    token = request.headers.get('Authorization','').removeprefix('Bearer ').strip()
    if not token: raise PermissionError('Missing guest token')
    client = get_supabase(token)
    return client, str(client.auth.get_user(token).user.id)
@app.errorhandler(Exception)
def error(e):
    if isinstance(e, HTTPException): return jsonify(error=e.description), e.code
    app.logger.exception('Request failed')
    if isinstance(e, RuntimeError): return jsonify(error=str(e)), 502
    return jsonify(error='Request failed. Check terminal and configuration.'), 401 if isinstance(e,PermissionError) else 500
@app.get('/')
def home(): return render_template('index.html')
@app.post('/api/guest')
def guest():
    c = get_supabase()
    refresh = (request.get_json(silent=True) or {}).get('refresh_token')
    try:
        r = c.auth.refresh_session(refresh) if refresh else c.auth.sign_in_anonymously()
    except Exception as e:
        app.logger.exception('Guest authentication failed')
        return jsonify(error='Guest authentication failed. Check the terminal, project URL, publishable key and anonymous sign-ins.'), 401
    return jsonify(token=r.session.access_token,refresh_token=r.session.refresh_token)
@app.get('/api/ai-status')
def status():
    try:
        r=requests.get(URL+'/api/tags',timeout=5); r.raise_for_status()
        ok=any(m.get('name')==MODEL for m in r.json()['models'])
    except requests.RequestException: ok=False
    return jsonify(connected=ok,model=MODEL,provider='Ollama'),200 if ok else 503
@app.post('/api/generate')
def generate():
    c,uid=user(); d=request.get_json(); s=d.get('settings',{})
    try:
        assert all(str(s.get(k,'')).strip() for k in ['name', 'syllabus', 'date', 'hours', 'days'])
        date.fromisoformat(s['date'])
        assert int(s["days"]) in (7,15,30) and 0 < float(s["hours"]) <= 8
    except (AssertionError,ValueError,TypeError,KeyError): return jsonify(error='Check your input fields.'),400
    if date.fromisoformat(s['date']) - timedelta(days=int(s['days'])) < date.today():
        return jsonify(error='Choose a shorter duration or a later exam date so the plan starts today or later.'),400
    items=generate_plan(s,d.get('previous',[]))
    plan={'settings':s,'items':items}
    c.table(TABLES['history']).insert({'user_id':uid,'data':plan}).execute()
    return jsonify(plan=plan,model=MODEL,provider='Ollama')
@app.route('/api/<kind>',methods=['GET','POST'])
def records(kind):
    if kind not in TABLES: return jsonify(error='Unknown route'),404
    c,uid=user(); t=c.table(TABLES[kind])
    if request.method=='POST':
        if kind=='history': return jsonify(error='Use generate'),400
        t.insert({'user_id':uid,'data':request.get_json()}).execute()
        return jsonify(success=True)
    return jsonify(records=t.select('*').eq('user_id',uid).order('created_at',desc=True).limit(100).execute().data)
@app.delete('/api/<kind>/<rid>')
def remove(kind,rid):
    if kind not in TABLES: return jsonify(error='Unknown route'),404
    c,uid=user(); c.table(TABLES[kind]).delete().eq('user_id',uid).eq('id',rid).execute()
    return jsonify(success=True)
if __name__=='__main__': app.run(host='127.0.0.1',port=5003,debug=False)
