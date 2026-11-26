"""Gap-aware optical phenology on a fixed 40 m grid. CPU only."""
import numpy as np
import pandas as pd
from scipy.signal import savgol_filter,find_peaks
from scipy.linalg import solve_banded
from pathlib import Path
from functools import lru_cache
import rasterio as rio
from rasterio.transform import Affine
from rasterio.warp import transform_bounds

AOI=(-.59,11.41,-.47,11.52)
CRS='EPSG:32630'; NODATA=-9999.
START=pd.Timestamp('2023-08-14'); DATES=pd.date_range(START,'2026-05-01',freq='10D'); CENTERS=DATES+pd.Timedelta(days=5)
YEARS=[2024,2025]; METRICS=['cycles','sos','pos','eos','los','amplitude','dry_peak','valid_bins','max_gap']

def grid():
    l,b,r,t=transform_bounds('EPSG:4326',CRS,*AOI,densify_pts=21); s=40
    l,b=np.floor(np.array([l,b])/s)*s; r,t=np.ceil(np.array([r,t])/s)*s
    return dict(crs=CRS,transform=[s,0,float(l),0,-s,float(t)],width=int(round((r-l)/s)),height=int(round((t-b)/s)))
def shape(g): return (g['height'],g['width'])
def write_tif(path,arr,g,bands):
    arr=np.asarray(arr,dtype=np.float32); arr=arr[None] if arr.ndim==2 else arr
    assert arr.shape==(len(bands),*shape(g)); path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_suffix('.partial.tif')
    with rio.open(tmp,'w',driver='GTiff',width=g['width'],height=g['height'],count=len(bands),dtype='float32',crs=g['crs'],transform=Affine(*g['transform']),nodata=NODATA,compress='deflate',photometric='MINISBLACK') as dst:
        dst.write(np.where(np.isfinite(arr),arr,NODATA)); dst.descriptions=tuple(bands)
    tmp.replace(path)
def read_tif(path,g,bands):
    with rio.open(path) as src:
        assert src.shape==shape(g) and src.count==len(bands) and src.crs==rio.crs.CRS.from_user_input(g['crs'])
        assert src.transform.almost_equals(Affine(*g['transform']),precision=1e-6) and tuple(src.descriptions)==tuple(bands)
        return src.read(masked=True).filled(np.nan).astype('float32')

def segments(y,max_gap=3):
    """Split observed support at gaps with > max_gap missing bins; no extrapolation."""
    v=np.flatnonzero(np.isfinite(y)); return [s for s in np.split(v,np.flatnonzero(np.diff(v)>max_gap+1)+1) if len(s)>=3]

@lru_cache(maxsize=256)
def penalty_banded(n,lam):
    d=np.diff(np.eye(n),n=2,axis=0); mat=lam*(d.T@d); band=np.zeros((5,n))
    for k in range(-2,3): band[2-k,max(0,k):n+min(0,k)]=np.diag(mat,k)
    return band

def smooth(y,method='whittaker',lam=10,max_gap=3):
    y=np.asarray(y,float); out=np.full_like(y,np.nan)
    for obs in segments(y,max_gap):
        a,b=obs[0],obs[-1]+1;n=b-a
        if n<5: continue
        z=y[a:b]; ok=np.isfinite(z); x=np.arange(n)
        if method=='savgol':
            interp=np.interp(x,x[ok],z[ok]); result=savgol_filter(interp,5,2,mode='interp')
        elif method=='whittaker':
            # Weighted least squares with second-difference penalty; missing samples weight zero.
            band=penalty_banded(n,lam).copy(); band[2]+=ok
            result=solve_banded((2,2),band,np.where(ok,z,0.))
        else: raise ValueError(method)
        out[a:b]=np.clip(result,-1,1)
    return out

def crossings(curve,raw,threshold=.25,prominence=.15):
    """Find complete vegetation cycles with observed support at both crossings."""
    cycles=[]; finite=np.flatnonzero(np.isfinite(curve))
    for seg in np.split(finite,np.flatnonzero(np.diff(finite)>1)+1):
        if len(seg)<7: continue
        z=curve[seg]; peaks,_=find_peaks(z,prominence=prominence,distance=8,height=.25)
        # Use valleys between adjacent detected peaks as nonoverlapping search limits.
        valleys=[0]+[int(p+np.argmin(z[p:q+1])) for p,q in zip(peaks[:-1],peaks[1:])]+[len(z)-1]
        for j,p in enumerate(peaks):
            l=valleys[j]; r=valleys[j+1]
            lb=l+int(np.argmin(z[l:p+1])); rb=p+int(np.argmin(z[p:r+1])); amp=min(z[p]-z[lb],z[p]-z[rb])
            if amp<prominence: continue
            lt=z[lb]+threshold*(z[p]-z[lb]); rt=z[rb]+threshold*(z[p]-z[rb])
            left=np.flatnonzero((z[lb:p]<lt)&(z[lb+1:p+1]>=lt)); right=np.flatnonzero((z[p:rb]>rt)&(z[p+1:rb+1]<=rt))
            if not len(left) or not len(right): continue
            i=lb+left[-1]; k=p+right[0]
            start=seg[i]+(lt-z[i])/(z[i+1]-z[i]); end=seg[k]+(z[k]-rt)/(z[k]-z[k+1]); peak=seg[p]
            # Each event must be supported by nearby genuine observations, not just smoothing.
            observed=np.flatnonzero(np.isfinite(raw)); duration=10*(end-start)
            if not 40<=duration<=250 or min(abs(observed-start))>2 or min(abs(observed-end))>2 or min(abs(observed-peak))>2: continue
            if ((observed>=start)&(observed<=end)).sum()<4: continue
            cycles.append((start,peak,end,duration,amp))
    return cycles

def summarize(raw,curve,year,threshold=.25,prominence=.15):
    yr=CENTERS.year==year; observed=np.flatnonzero(np.isfinite(raw)&yr); n=len(observed)
    inds=np.flatnonzero(yr); gap=int(max(np.diff(np.r_[inds[0]-1,observed,inds[-1]+1]))-1)
    result=np.full(len(METRICS),np.nan,dtype=np.float32); result[-2:]=n,gap
    # Annual count is conservatively masked when coverage is insufficient.
    if n<18 or gap>6: return result
    events=[e for e in crossings(curve,raw,threshold,prominence) if CENTERS[int(e[1])].year==year]
    result[0]=len(events); result[6]=sum(CENTERS[int(e[1])].month in [1,2,3,4,11,12] for e in events)
    if events:
        s,p,e,d,a=max(events,key=lambda v:v[4]); origin=(CENTERS[0]-pd.Timestamp(f'{year}-01-01')).days
        result[1:6]=[origin+10*s+1,origin+10*p+1,origin+10*e+1,d,a]
    return result

def map_metrics(cube,crop,method='whittaker',lam=10,threshold=.25,prominence=.15):
    assert cube.shape[0]==len(DATES)
    out=np.full((2,len(METRICS),*crop.shape),np.nan,np.float32)
    for r,c in zip(*np.where(crop)):
        y=cube[:,r,c]; z=smooth(y,method,lam)
        for j,yr in enumerate(YEARS): out[j,:,r,c]=summarize(y,z,yr,threshold,prominence)
    return out
