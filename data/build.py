# (c) 2026 Nandini Kalita - JobAstra. All rights reserved. See the LICENSE file.
# Needs: npm install india-state-district country-state-city (run inside data/)
import json,re,subprocess,hashlib,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
NM=os.environ.get('NODE_MODULES',os.path.abspath('node_modules'))
R=lambda f,c='|':[l.split(c) for l in open(f,encoding='utf8').read().split('\n') if l.strip()]
jobs=[]
EN=dict(l.split('=',1) for l in open('en.txt',encoding='utf8').read().split('\n') if l.strip())
import sys;sys.path.insert(0,'../scripts');from config import helper,DEG,FLD,fields_of  # driver, guard, peon, mali jaisi naukri
DF=dict(vet='bvsc,mvsc,bfsc,mfsc,d_vet',lib='blib,mlib',agri='bsc_agri,msc_agri,bsc_hort,msc_hort,d_agri',law='llb',health='gnm,anm,bscn,mbbs,md,bds,dmlt,bmlt,d_pharm,bpharm,bams,bhms,d_rad',it='bca,mca,bsc_cs,e_cs,msc_cs')  # degree -> field
for p in R('jobs.txt','~'):
    x=dict(kv.split('=',1) for kv in p[13].split(';;') if '=' in kv)
    j=dict(id='j'+hashlib.md5((p[0]+p[1]).encode()).hexdigest()[:7],t=p[0],o=p[1],n=int(p[2]) if p[2] else 0,q=[q for q in p[3].split(',') if q],s=p[4],d=p[5],c=p[6],a=p[7],l=p[8],m=p[9],k=p[10],v=int(p[11]),u=p[12])
    if x.pop('wide',''):j['w']=1  # Central sansthan: doosre rajya wale bhi apply kar sakte hain
    if 'only' in x:j['z']=x.pop('only').split(',')  # sirf in rajyon ke log
    if 'per' in x:j['sp']={a.split(':')[0]:int(a.split(':')[1]) for a in x.pop('per').split(',')}  # kis rajya mein kitni post
    if x.pop('ct',''):j['ct']=1  # contract ya temporary
    if helper(p[0]):j['hp']=1
    for a,k in(('any','any'),('deg','g')):  # any = kisi bhi vishay wale, g = sirf in degree wale
        if a in x:
            j[k]=[z for z in x.pop(a).split(',') if z];assert all(z in DEG for z in j[k]),(p[0],j[k])
    if 'any' not in j and 'g' not in j and set(j['q'])&{'8','10','12'}:j['any']=[z for z in j['q'] if z in('8','10','12')]  # 8th, 10th, 12th mein vishay ki shart nahi hoti
    if 'dn' in x:j['dn']={a.split(':')[0]:int(a.split(':')[1]) for a in x.pop('dn').split(',')}  # degree ke hisaab se kitni post
    j['f']=fields_of(p[0]+' ~ '+p[1]+' ~ '+x.get('loc',''),p[10],j.get('hp'))
    g=set(j.get('g',[]))
    for k,ds in DF.items():
        if k not in j['f'] and g&set(ds.split(',')) and (len(g)<=8 or k in('vet','lib')):j['f'].append(k)
    if 'ck' in x:j['ck']=x.pop('ck')  # the day this job was read again, if later than the whole list
    if 'pm' in x:  # mahine ki fixed salary
        j['p']=[int(a) for a in x.pop('pm').split('-')];r=[f'₹{a:,}' for a in j['p']]
        x['pay']=' se '.join(r)+' mahina, fixed';EN[x['pay']]=' to '.join(r)+' a month, fixed'
    if x:
        j['x']=x;j['e']={k:v if k=='send' else EN[v] for k,v in x.items()}
    if p[1]=='Guwahati Municipal Corporation':j['u']='https://gmc.assam.gov.in/document-details/advertisement-notice-engagement-'+('office-assistants-guwahati-municipal-corporation-contractual-basis' if p[0]=='Office Assistant' else 'multi-purpose-assistants-guwahati-municipal-corporation-under')
    if p[14]:j['r']=p[14].split('|')
    jobs.append(j)
assert len({j['id'] for j in jobs})==len(jobs)
# Official site, exact notice, recruitment page and result page of each organisation. org.txt: name|site|opened in our check (1/0)|recruitment page|result page
from urllib.parse import urlparse
HO=lambda u:urlparse(u).netloc.replace('www.','')
ORG={p[0]:p for p in R('org.txt')}
NOTE=[p for p in R('notice.txt','~')]  # organisation~start of the post name~exact official notice~opened (1/0)
SEEN={HO(u) for j in jobs if j['v']==1 for u in (j.get('u',''),(j.get('r') or ['',''])[1]) if u}  # official pages already read for a job
OPENED={HO(p[1]) for p in ORG.values() if p[2]=='1'}
for j in jobs:
    o=ORG.get(j['o']);k={}
    ok=lambda u,f=0:1 if f or HO(u) in SEEN else 0
    if o:
        k['s']=[o[1],ok(o[1],int(o[2]))]
        if o[4]:k['r']=[o[4],1]
    n=next((p for p in NOTE if p[0]==j['o'] and j['t'].startswith(p[1])),None)
    r=j.get('r')
    if n:k['n']=[n[2],ok(n[2],int(n[3]))]
    elif r and (j['v']==1 or re.search('official',r[0],re.I)):k['n']=[r[1],1 if j['v']==1 else ok(r[1])]
    elif j.get('u') and re.search(r'\.pdf($|\?)|document-details',j['u'],re.I):k['n']=[j['u'],ok(j['u'])]
    elif o and o[3]:k['n']=[o[3],1,1]  # no exact notice yet: the recruitment page of the same official site
    if j.get('u') and not re.search(r'\.pdf($|\?)|document-details',j['u'],re.I):k['a']=[j['u'],1 if j['v']==1 else ok(j['u'],HO(j['u']) in OPENED)]
    if k:j['lk']=k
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
N=[]
for p in R('news.txt','~'):
    if p[0][0]=='#':continue
    assert len(p)==15 and (p[1]=='IN' or p[1] in D) and p[2] in('elaan','notice','form','exam','cal'),p[0]
    n=dict(id='n-'+p[0],s=p[1],k=p[2],d=p[3],h=p[4],v=int(p[5]),t=p[7:9],b=p[9:11],w=p[11:13])
    if p[6]:n['j']=next((j['id'] for j in jobs if j['t']==p[6] and j['s'] in(p[1],'IN')),None);assert n['j'],p[6]
    n['r']=[x.split('|') for x in p[13].split(';') if x];n['u']=p[14].split('|')
    assert n['u'][1:] or n['r'],p[0];assert all(x[1].startswith('https://') for x in n['r']+([n['u']] if n['u'][1:] else [])),p[0]
    N.append(n)
assert len({n['id'] for n in N})==len(N)
if os.path.exists('posts.json'):N=json.load(open('posts.json',encoding='utf8'))+N  # "Naya post" form se aayi suchna
CH={k:v for k,v in json.load(open('channels.json',encoding='utf8')).items() if v}
assert all(v.startswith('https://') for v in CH.values()),CH
json.dump(dict(news=N,ch=CH),open('../docs/news.json','w'),ensure_ascii=False)
print('news',len(N),len({n['s'] for n in N}))
json.dump(dict(checked='2026-12-28',jobs=jobs,dg={k:v[:2]+[v[2],v[3],v[4]] for k,v in DEG.items()},fl={k:dict(n=v['n'],i=v['i'],d=v['d'],l=v['l']) for k,v in FLD.items()}),open('../docs/jobs.json','w'),ensure_ascii=False)
CO=[]
for p in R('company.txt','~'):
    if p[0][0]=='#':continue
    assert len(p)==16 and p[14].startswith('https://') and p[2] in('bank','ins','fin','it','shop','care','make','course'),p[0]
    c=dict(id='c-'+p[0],n=p[1],k=p[2],q=[q for q in p[3].split(',') if q],fr=int(p[4] or 0),s=p[5].split(','),r=p[6:8],u=p[14],v=int(p[15]))
    for k,i in(('p',8),('f',10),('w',12)):
        assert bool(p[i])==bool(p[i+1]),(p[0],k)
        if p[i]:c[k]=p[i:i+2]
    c['fl']=sorted(set(fields_of(p[1]))|set({'bank':['bank'],'ins':['bank'],'fin':['bank'],'it':['it'],'make':['trade']}.get(p[2],[]))|set({'delhivery-sdp':['post'],'nats':['trade'],'naps':['trade'],'hcl-techbee':['it'],'gmr-airports':['airport'],'taj-hotels':['hotel'],'swiggy':['post','shop']}.get(p[0],[])))
    CO.append(c)
assert len({c['id'] for c in CO})==len(CO)
TR=dict(l.split('=',1) for l in open('tr.txt',encoding='utf8').read().split('\n') if l.strip())  # Hinglish = English
HW=re.compile(r"\b(aur|ka|ki|ke|ko|mein|hai|bharti|sahayata|muft|kaagaz|praman|jaankari|sabhi|purane|chalu|suchna)\b",re.I)
left=[x for x in [s[k] for s in S for k in('t','doc') if s.get(k)]+[l['n'] for l in L]+[a[0] for l in L for a in l['l']]+[c['n'] for c in CO] if HW.search(x) and x not in TR]
assert not left,('data/tr.txt mein English likhein:',left)
ST=[dict(g=p[0],n=p[1],u=p[2],ok=int(p[3])) for p in R('sites.txt') if p[0][0]!='#']  # job sites, newspapers and exam sites that are not official
json.dump(dict(schemes=S,links=L,co=CO,tr=TR,sites=ST),open('../docs/schemes.json','w'),ensure_ascii=False)
json.dump(P,open('../docs/places.json','w'),ensure_ascii=False)
print('company',sum(c['k']!='course' for c in CO),'course',sum(c['k']=='course' for c in CO))
print(len(jobs),len(S),len(L),sum(len(v['c']) for v in P.values()),miss,sum(j['n'] for j in jobs),{k:sum(1 for j in jobs if j['s']==k) for k in P if not any(j['s']==k for j in jobs)})
