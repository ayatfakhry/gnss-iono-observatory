import georinex as gr, numpy as np, pandas as pd, sys, re
f1,f2=1575.42e6,1227.60e6; c=299792458.; l1,l2=c/f1,c/f2; K=40.3e16*(1/f2**2-1/f1**2)
MU=3.986005e14; OE=7.2921151467e-5
def parse_nav(fn):
    eph={}; L=open(fn).read().split('\n'); i=0
    while i<len(L) and 'END OF HEADER' not in L[i]: i+=1
    i+=1
    while i<len(L):
        l=L[i]
        if l[:1]=='G':
            blk=[l]+L[i+1:i+8]; i+=8
            v=[float(x.replace('D','E')) for x in re.findall(r'[-+]?\d\.\d{12}[DE][-+]\d\d',' '.join(b[4:] if k==0 else b for k,b in enumerate(blk[1:],0)) )] if False else None
            p=[l[23:42]]+[blk[k][4:] if True else '' for k in range(1,8)]
            nums=[]
            for k in range(1,8):
                s=blk[k]; nums+= [float(s[4+19*j:4+19*(j+1)].replace('D','E') or 0) for j in range(4)]
            t=pd.Timestamp(int(l[4:8]),int(l[9:11]),int(l[12:14]),int(l[15:17]),int(l[18:20]),int(l[21:23]))
            eph.setdefault(l[:3],[]).append((t,nums))
        else: i+=1
    return eph
def satpos(e,t):  # t Timestamp
    n=e[1]; crs,dn,M0=n[1],n[2],n[3]; cuc,ecc,cus,sqa=n[4],n[5],n[6],n[7]
    toe,cic,Om0,cis=n[8],n[9],n[10],n[11]; i0,crc,w,Omd=n[12],n[13],n[14],n[15]; idot=n[16]
    wk=n[18]
    A=sqa**2; n0=np.sqrt(MU/A**3)+dn
    tow=(t-pd.Timestamp('1980-01-06')).total_seconds()%604800
    tk=tow-toe; tk=(tk+302400)%604800-302400
    M=M0+n0*tk; E=M
    for _ in range(8): E=M+ecc*np.sin(E)
    nu=np.arctan2(np.sqrt(1-ecc**2)*np.sin(E),np.cos(E)-ecc); phi=nu+w
    du=cus*np.sin(2*phi)+cuc*np.cos(2*phi); dr=crs*np.sin(2*phi)+crc*np.cos(2*phi); di=cis*np.sin(2*phi)+cic*np.cos(2*phi)
    u=phi+du; r=A*(1-ecc*np.cos(E))+dr; i=i0+idot*tk+di
    xp,yp=r*np.cos(u),r*np.sin(u)
    Om=Om0+(Omd-OE)*tk-OE*toe
    return np.array([xp*np.cos(Om)-yp*np.cos(i)*np.sin(Om), xp*np.sin(Om)+yp*np.cos(i)*np.cos(Om), yp*np.sin(i)])
def elev(rec,sat):
    lat=np.arcsin(rec[2]/np.linalg.norm(rec)); lon=np.arctan2(rec[1],rec[0])
    d=sat-rec; e=np.array([-np.sin(lon),np.cos(lon),0]); n=np.array([-np.sin(lat)*np.cos(lon),-np.sin(lat)*np.sin(lon),np.cos(lat)]); u=np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
    return np.degrees(np.arcsin(d@u/np.linalg.norm(d)))
st,day=sys.argv[1],sys.argv[2]
fn=[x for x in __import__('glob').glob(f'{st}*_2024{day}0000_01D_30S_MO.rnx')][0]
hdr=gr.rinexheader(fn); rec=np.array(hdr['position'][:3]) if 'position' in hdr else None
if rec is None: rec=np.array([float(x) for x in re.search(r'APPROX POSITION XYZ',open(fn).read(20000)) and open(fn).read(20000).split('APPROX POSITION XYZ')[0].split('\n')[-1].split()])
eph=parse_nav(f'BRDC00IGS_R_2024{day}0000_01D_MN.rnx')
o=gr.load(fn,use='G',meas=['L1C','L2W','L2X'])
L2=o['L2W'] if o['L2W'].notnull().sum()>0 else o['L2X']
df=(o['L1C']*l1-L2*l2).to_pandas(); d=df.diff()
rot=(-df/K).diff()/0.5; rot=rot.where(d.abs()<=1.0)
roti=rot.rolling(10,min_periods=7).std()
# elevation every 5 min, interpolate
times=df.index[::10]; el=pd.DataFrame(index=times,columns=df.columns,dtype=float)
for sv in df.columns:
    if sv not in eph: continue
    for t in times:
        e=min(eph[sv],key=lambda x:abs((x[0]-t).total_seconds()))
        try: el.loc[t,sv]=elev(rec,satpos(e,t))
        except Exception: pass
el=el.reindex(df.index).interpolate(limit=12)
r=roti.where(el>30)
h=r.stack().groupby(level=0).mean().resample('1h').mean()
pd.DataFrame({'st':st,'doy':day,'hour':h.index.hour,'roti':h.values}).to_csv(f'r2_{st}_{day}.csv',index=False)
print(st,day,'ok mean',round(float(h.mean()),3),'maxh',round(float(h.max()),3),flush=True)
