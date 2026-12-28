# Needs: npm install india-state-district country-state-city (run inside data/)
import json,re,subprocess,hashlib,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
NM=os.environ.get('NODE_MODULES',os.path.abspath('node_modules'))
R=lambda f,c='|':[l.split(c) for l in open(f,encoding='utf8').read().split('\n') if l.strip()]
jobs=[]
EN=dict(l.split('=',1) for l in open('en.txt',encoding='utf8').read().split('\n') if l.strip())
for p in R('jobs.txt','~'):
    x=dict(kv.split('=',1) for kv in p[13].split(';;') if '=' in kv)
    j=dict(id='j'+hashlib.md5((p[0]+p[1]).encode()).hexdigest()[:7],t=p[0],o=p[1],n=int(p[2]) if p[2] else 0,q=[q for q in p[3].split(',') if q],s=p[4],d=p[5],c=p[6],a=p[7],l=p[8],m=p[9],k=p[10],v=int(p[11]),u=p[12])
    if x:
        j['x']=x;j['e']={k:v if k=='send' else EN[v] for k,v in x.items()}
    if p[1]=='Guwahati Municipal Corporation':j['u']='https://gmc.assam.gov.in/document-details/advertisement-notice-engagement-'+('office-assistants-guwahati-municipal-corporation-contractual-basis' if p[0]=='Office Assistant' else 'multi-purpose-assistants-guwahati-municipal-corporation-under')
    if p[14]:j['r']=p[14].split('|')
    jobs.append(j)
assert len({j['id'] for j in jobs})==len(jobs)
S=[]
for i,p in enumerate(R('central.txt')):
    S.append(dict(id='s%d'%i,s='IN',t=p[0],k=p[1],b=[p[2],p[3]],w=[p[4],p[5]],doc=p[6],h=[p[7],p[8]],u=p[9]))
for i,p in enumerate(R('assam.txt')):
    S.append(dict(id='sa%d'%i,s='AS',t=p[0],k=p[1],b=[p[2],p[3]],u='https://www.myscheme.gov.in/schemes/'+p[4],off=1))
kind=dict(month='women',year='women',once='business',sub='business',loan='business',text='women')
for p in R('state.txt'):
    if p[1]:
        k=kind[p[2]]
        if p[0] in('RJ',):k='youth'
        if p[0]=='AP':k='pension'
        if p[0]=='MZ':k='business'
        S.append(dict(id='sf'+p[0],s=p[0],t=p[1],k=k,f=[p[2],p[3]],w=[p[4],p[5]],u=p[6],src='HerWorkCircle guide, October 2026'))
    S.append(dict(id='sh'+p[0],s=p[0],t=p[7],k='health',f=['health',p[8]],u=p[9],src='CoverSure guide, December 2026'))
L=[]
names={}
js='const m=require("'+NM+'/india-state-district");const o={};for(const s of m.getAllStates())o[s.code]=[s.name||s.label,m.getDistricts(s.code)];console.log(JSON.stringify(o))'
D=json.loads(subprocess.check_output(['node','-e',js]))
REN={'KA':{'Shimoga':'Shivamogga','Belgaum':'Belagavi','Bellary':'Ballari','Gulbarga':'Kalaburagi','Mysore':'Mysuru','Tumkur':'Tumakuru','Bijapur':'Vijayapura','Chikmagalur':'Chikkamagaluru','Bangalore':'Bengaluru Urban','Bangalore Urban':'Bengaluru Urban','Bangalore Rural':'Bengaluru Rural'},'AS':{'Karimganj':'Sribhumi (Karimganj)'}}
for k,v in D.items():v[1]=sorted({REN.get(k,{}).get(d.strip(),d.strip()) for d in v[1]})
for p in R('links.txt'):
    L.append(dict(n=p[0],s=p[1],k=p[2],ok=int(p[3]),l=[a.split('=',1) for a in p[4].split(';')]))
for p in R('results.txt'):
    L.append(dict(n=p[1],s=p[0],g=p[2],ok=int(p[3]),l=[a.split('=',1) for a in p[4].split(';')]))
for l in open('psc.txt').read().split('\n'):
    if l.strip():
        c,u=l.split();L.append(dict(n=D[c][0]+' PSC',s=c,k='exam',ok=1,l=[['Official site: Apply aur Result',u]]))
base=NM+'/country-state-city/lib/assets/'
st={s['isoCode']:s['name'] for s in json.load(open(base+'state.json')) if s['countryCode']=='IN'}
nm=lambda s:re.sub('[^a-z]','',s.lower().replace('&','and').replace('islands','').replace('orissa','odisha'))
inv={nm(v[0]):k for k,v in D.items()}
C={k:set() for k in D}
miss=set()
for r in json.load(open(base+'city.json')):
    if r[1]!='IN':continue
    n=nm(st.get(r[2],''));k=inv.get(n)
    if not k:
        if 'dadra' in n or 'daman' in n:k='DH'
        elif 'pondicherry' in n:k='PY'
        else: miss.add(st.get(r[2]));continue
    C[k].add(r[0])
fix={'Gurgaon':'Gurugram','Belgaum':'Belagavi','Chittaurgarh':'Chittorgarh'}
for k in C:C[k]={fix.get(c,c) for c in C[k]}
for j in jobs:
    j['c']=fix.get(j['c'],j['c'])
    if j['d'] and j['d'] not in D[j['s']][1]:print('DIST?',j['s'],j['d'],[d for d in D[j['s']][1] if d[:3]==j['d'][:3]])
    if j['c']:C[j['s']].add(j['c'])
    assert j['s']=='IN' or j['s'] in D,j
P={k:dict(n=v[0],d=sorted(v[1]),c=sorted(C[k])) for k,v in D.items()}
Q=[]
for l in open('quiz.txt',encoding='utf8').read().split('\n'):
    if l.startswith('#'):k,h,e=l[1:].split('|');Q.append(dict(k=k,n=[h,e],q=[]))
    elif l.strip():
        p=l.split('|');assert len(p)==8,l
        two=[o.split('~') for o in p[2:6]];assert len({o[0] for o in two})==4,l
        Q[-1]['q'].append([p[0],p[1],two,p[6],p[7]])
json.dump(Q,open('../docs/quiz.json','w'),ensure_ascii=False)
print('quiz',{q['k']:len(q['q']) for q in Q})
if os.path.exists('extra.json'):
    have={j['id'] for j in jobs};jobs=[j for j in json.load(open('extra.json')) if j['id'] not in have]+jobs
json.dump(dict(checked='2026-12-28',jobs=jobs),open('../docs/jobs.json','w'),ensure_ascii=False)
json.dump(dict(schemes=S,links=L),open('../docs/schemes.json','w'),ensure_ascii=False)
json.dump(P,open('../docs/places.json','w'),ensure_ascii=False)
print(len(jobs),len(S),len(L),sum(len(v['c']) for v in P.values()),miss,sum(j['n'] for j in jobs),{k:sum(1 for j in jobs if j['s']==k) for k in P if not any(j['s']==k for j in jobs)})
