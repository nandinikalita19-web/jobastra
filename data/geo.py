"""Makes docs/geo.json: which district each small square of the map (0.05 degree, about 5 km) falls in.
The app uses it on the phone itself to turn a location into a state and district, so no location is ever sent out.
Needs shapely and two files from github.com/wmgeolab/geoBoundaries (releaseData/gbOpen/IND) in the folder given as argument:
geoBoundaries-IND-ADM1_simplified.geojson (DataMeet India community, CC BY 2.5 IN) and geoBoundaries-IND-ADM2_simplified.geojson (Pathways Data, ODbL 1.0)."""
import json,re,collections,difflib,sys,os,pathlib,unicodedata,gzip
from shapely.geometry import shape,Point
from shapely import STRtree,make_valid
R0=pathlib.Path(__file__).resolve().parent.parent;os.chdir(sys.argv[1])
P=json.load(open(R0/'docs/places.json'))
norm=lambda s:re.sub('[^a-z]','',s.lower().replace('&','and'))
A1=json.load(open('geoBoundaries-IND-ADM1_simplified.geojson'))['features'];A2=json.load(open('geoBoundaries-IND-ADM2_simplified.geojson'))['features']
s1=[make_valid(shape(f['geometry'])) for f in A1];s2=[make_valid(shape(f['geometry'])) for f in A2]
n1=[f['properties']['shapeName'] for f in A1];n2=[f['properties']['shapeName'] for f in A2]
T1=STRtree(s1);T2=STRtree(s2)
S=0.05;X0,Y0,X1,Y1=68.0,6.5,97.5,37.6
W=round((X1-X0)/S);H=round((Y1-Y0)/S)
rows=[]
vote=collections.defaultdict(collections.Counter)
for r in range(H):
    pts=[Point(X0+(c+.5)*S,Y0+(r+.5)*S) for c in range(W)]
    a=[-1]*W;b=[-1]*W
    q=T2.query(pts,predicate='within');
    for i,j in q.T:a[i]=int(j)
    q=T1.query(pts,predicate='within')
    for i,j in q.T:b[i]=int(j)
    for x,y in zip(a,b):
        if x>=0 and y>=0:vote[x][y]+=1
    rows.append((a,b))
# tiny districts that hold no cell centre
for j in range(len(s2)):
    if j not in vote:
        p=s2[j].representative_point()
        for i in T1.query(p,predicate='within'):vote[j][int(i)]+=1
for j,s in enumerate(s2):
    for part in getattr(s,'geoms',[s]):
        if part.geom_type!='Polygon':continue
        p=part.representative_point();r,c=int((p.y-Y0)/S),int((p.x-X0)/S)
        if 0<=r<H and 0<=c<W and rows[r][0][c]<0 and rows[r][1][c]<0:rows[r][0][c]=j
A=lambda s:unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode()
norm=lambda s:re.sub('[^a-z]','',A(s).lower().replace('&','and').replace('(','').replace(')',''))
sc={norm(v['n']):k for k,v in P.items()}
def st(n):
    k=norm(n)
    if k in sc:return sc[k]
    if 'dadra' in k:return 'DH'
    m=difflib.get_close_matches(k,sc,1,.7);return sc[m[0]]
S1=[st(n) for n in n1]
ST={j:S1[v.most_common(1)[0][0]] for j,v in vote.items()}
out={};bad=[]
for j,n in enumerate(n2):
    s=ST[j];ds={norm(d):d for d in P[s]['d']};k=norm(n)
    if k in ds:out[j]=(s,ds[k]);continue
    m=difflib.get_close_matches(k,ds,1,.84)
    if m:out[j]=(s,ds[m[0]]);print('~',s,n,'->',ds[m[0]])if m[0][:4]!=k[:4] else 0;continue
    bad.append((s,n))
used=set(out.values());miss=[(s,d) for s,v in P.items() for d in v['d'] if (s,d) not in used]
print('ok',len(out),'bad',len(bad),'unused ours',len(miss))
g=collections.defaultdict(lambda:[[],[]])
for s,n in bad:g[s][0].append(n)
for s,n in miss:g[s][1].append(n)
for s,(a,b) in sorted(g.items()):print(s,'| MAP:',a,'| OURS:',b)
dup=[k for k,c in collections.Counter(out.values()).items() if c>1];print('dup',dup)
AL={'AR':{'Dibang Valley':'Upper Dibang Valley'},'AS':{'Karimganj':'Sribhumi (Karimganj)'},'BR':{'Pashchim Champaran':'West Champaran','Purba Champaran':'East Champaran','Kaimur (Bhabua)':'Kaimur'},
'CG':{'Uttar Bastar Kanker':'Kanker','Dakshin Bastar Dantewada':'Dantewada','Baloda Bazar':'Baloda Bazar-Bhatapara','Koriya':'Korea'},
'DL':{**{k:k.strip()+' Delhi' for k in ['North West','East','South West','West','South','North ','North East','South East','Central']},'Shahdara':'Shahdara district'},
'GJ':{'Batod':'Botad','Dohad':'Dahod','Kachchh':'Kutch','The Dangs':'Dang','Mahesana':'Mehsana'},'HR':{'Gurgaon':'Gurugram','Mewat':'Nuh'},'JH':{'Pashchimi Singhbhum':'West Singhbhum','Purbi Singhbhum':'East Singhbhum'},
'JK':{'Shupiyan':'Shopian','Badgam':'Budgam','Punch':'Poonch'},'KA':{'Mysore':'Mysuru','Bijapur':'Vijayapura','Gulbarga':'Kalaburagi','Shimoga':'Shivamogga','Bellary':'Ballari','Bangalore Rural':'Bengaluru Rural','Belgaum':'Belagavi','Bangalore':'Bengaluru Urban'},
'LA':{'Leh(Ladakh)':'Leh'},'MH':{'Raigarh':'Raigad','Bid':'Beed','Mumbai':'Mumbai City'},'MP':{'Hoshangabad':'Narmadapuram','Narsimhapur':'Narsinghpur','Agar':'Agar Malwa'},
'OD':{'Subarnapur':'Subarnapur (Sonepur)','Debagarh':'Debagarh (Deogarh)','Bargarh':'Bargarh (Baragarh)','Baleshwar':'Balasore','Baudh':'Boudh (Bauda)'},'PB':{'Muktsar':'Sri Muktsar Sahib'},'RJ':{'Dhaulpur':'Dholpur'},
'SK':{'North District':'North Sikkim','South District':'South Sikkim','West District':'West Sikkim','East District':'East Sikkim'},'TG':{'Bhadradri':'Bhadradri Kothagudem','Komaram Bheem':'Kumuram Bheem Asifabad','Jayashankar':'Jayashankar Bhupalpally','Medchal':'Medchal–Malkajgiri','Jogulamba':'Jogulamba Gadwal'},
'TR':{'Sipahijula':'Sepahijala'},'UK':{'Garhwal':'Pauri Garhwal'},'UP':{'Kanshiram Nagar':'Kasganj','Kheri':'Lakhimpur Kheri','Mahamaya Nagar':'Hathras','Jyotiba Phule Nagar':'Amroha','Sant Ravidas Nagar (Bhadohi)':'Bhadohi'},
'WB':{'South Twenty Four Parganas':'South 24 Parganas','North Twenty Four Parganas':'North 24 Parganas','Haora':'Howrah','Barddhaman':'Purba Bardhaman','Koch Bihar':'Cooch Behar','Hugli':'Hooghly'}}
FIN={}
for j,n in enumerate(n2):
    s=ST[j];a=AL.get(s,{}).get(n)
    if n=='Yanam':FIN[j]=('PY','Yanam');continue
    if s=='AP':FIN[j]=(s,'');continue   # Andhra redrew its districts after this map was made
    if a:assert a in P[s]['d'],(s,a);FIN[j]=(s,a)
    else:FIN[j]=out.get(j,(s,''))
print('state only:',[(FIN[j][0],n2[j]) for j in FIN if not FIN[j][1] and FIN[j][0]!='AP'])
keys=sorted(set(FIN.values())|{(s,'') for s in P});ix={k:i for i,k in enumerate(keys)}
# rows as runs: [length, area] pairs; where the district map has no answer, the state map is used
enc=[]
B='0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-_'
def b(n):
    s=''
    while True:
        s=B[n%64]+s;n//=64
        if not n:return s
R=[]
for a,c in rows:
    line=[]
    for x,y in zip(a,c):
        v=ix[FIN[x]] if x>=0 else ix[(S1[y],'')] if y>=0 else -1
        # state comes from the state map when both speak and differ
        if x>=0 and y>=0 and FIN[x][0]!=S1[y]:v=ix[(S1[y],'')]
        line.append(v)
    runs=[];
    for v in line:
        if runs and runs[-1][1]==v:runs[-1][0]+=1
        else:runs.append([1,v])
    if runs[-1][1]<0:runs.pop()
    R.append(','.join(b(n)+('' if v<0 else '.'+b(v)) for n,v in runs))
from shapely.geometry import shape
json.dump(dict(src='District map: Pathways Data (ODbL 1.0) and DataMeet India (CC BY 2.5 IN), through geoBoundaries',x=68.0,y=6.5,s=0.05,a=[[s,d] for s,d in keys],r=R),open(R0/'docs/geo.json','w'),ensure_ascii=False,separators=(',',':'))
f=R0/'docs/geo.json';print(os.path.getsize(f),len(gzip.compress(open(f,'rb').read())),len(keys))
def look(lat,lon):
    g=json.load(open(f));r=int((lat-g['y'])/g['s']);c=int((lon-g['x'])/g['s'])
    if not 0<=r<len(g['r']):return None
    n=0
    for t in g['r'][r].split(','):
        L,_,v=t.partition('.');k=0
        for ch in L:k=k*64+B.index(ch)
        n+=k
        if c<n:
            if not v:return None
            k=0
            for ch in v:k=k*64+B.index(ch)
            return g['a'][k]
for nm,la,lo in [('Guwahati',26.1445,91.7362),('Dispur',26.14,91.79),('Tezpur',26.633,92.8),('Dibrugarh',27.4728,94.912),('Silchar',24.8333,92.7789),('Jorhat',26.7509,94.2037),('Nagaon',26.35,92.68),('Mumbai',19.076,72.8777),('Delhi CP',28.6315,77.2167),('Noida',28.5355,77.391),('Gurugram',28.4595,77.0266),('Chandigarh',30.7333,76.7794),('Patna',25.5941,85.1376),('Lucknow',26.8467,80.9462),('Kolkata',22.5726,88.3639),('Howrah',22.5958,88.2636),('Chennai',13.0827,80.2707),('Puducherry',11.9416,79.8083),('Shillong',25.5788,91.8933),('Srinagar',34.0837,74.7973),('Port Blair',11.6234,92.7265),('Kavaratti',10.5593,72.6358),('Daman',20.3974,72.8328),('Dhaka',23.81,90.41),('Vijayawada',16.5062,80.648),('Bengaluru',12.9716,77.5946),('Hyderabad',17.385,78.4867),('Bhopal',23.2599,77.4126),('Leh',34.1526,77.577),('Kohima',25.67,94.11),('Agartala',23.8315,91.2868),('Itanagar',27.0844,93.6053),('Dimapur',25.9,93.73),('Panaji',15.4909,73.8278)]:print(nm,look(la,lo))
