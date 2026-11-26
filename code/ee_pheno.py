"""Earth Engine acquisition on the fixed grid; no external data credentials stored."""
import ee,requests,numpy as np,pandas as pd
import phenology as ph
from rasterio.io import MemoryFile
from rasterio.transform import Affine
import rasterio as rio
from pathlib import Path

def initialize(project):
    try: ee.Initialize(project=project)
    except ee.EEException: ee.Authenticate(); ee.Initialize(project=project)
    print('Connected:',ee.Number(1).getInfo())
def aoi(): return ee.Geometry.Rectangle(list(ph.AOI),proj='EPSG:4326',geodesic=False)
def projection(g): return ee.Projection(g['crs'],g['transform'])
def collection(): return ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(aoi()).filterDate(str(ph.DATES[0].date()),str((ph.DATES[-1]+pd.Timedelta(days=10)).date()))
def aggregate(im,p,dst): return im.setDefaultProjection(p).reduceResolution(reducer=ee.Reducer.mean(),maxPixels=1024).reproject(dst)
def prep(im,g):
    p=im.select('B8').projection(); dst=projection(g); scl=im.select('SCL').reproject(p)
    good=scl.eq(4).Or(scl.eq(5)); ndvi=im.normalizedDifference(['B8','B4']).rename('ndvi').updateMask(good)
    coverage=aggregate(ndvi.mask().unmask(0,False),p,dst)
    return aggregate(ndvi,p,dst).updateMask(coverage.gte(.5)).toFloat().copyProperties(im,['system:time_start'])
def composite(start,g):
    start=pd.Timestamp(start); end=start+pd.Timedelta(days=10); proj=projection(g)
    selected=collection().filterDate(str(start.date()),str(end.date())).map(lambda im:prep(im,g))
    empty=ee.Image.constant(0).rename('ndvi').toFloat().updateMask(ee.Image.constant(0)).setDefaultProjection(proj)
    col=selected.merge(ee.ImageCollection.fromImages([empty])); name=start.strftime('%Y%m%d')
    median=col.median().rename('ndvi_'+name).setDefaultProjection(proj)
    count=col.count().unmask(0).rename('count_'+name).setDefaultProjection(proj)
    return median.addBands(count).toFloat()
def crop_image(g):
    lc=ee.ImageCollection('ESA/WorldCover/v200').first().select('Map')
    return aggregate(lc.eq(40).rename('crop_fraction'),lc.projection(),projection(g)).toFloat()
def bands(dates): return [f'{b}_{pd.Timestamp(d).strftime("%Y%m%d")}' for d in dates for b in ['ndvi','count']]
def batch_image(dates,g):
    images=[composite(d,g) for d in dates]; out=images[0]
    for im in images[1:]: out=out.addBands(im)
    return out
def download(image,path,g,names):
    path=Path(path)
    if path.exists(): ph.read_tif(path,g,names); print('Cached',path.name); return
    base=Affine(*g['transform']); out=np.full((len(names),*ph.shape(g)),np.nan,np.float32); image=image.select(names).toFloat().unmask(ph.NODATA,False)
    def fetch(r,c,h,w):
        tr=base*Affine.translation(c,r)
        try:
            url=image.getDownloadURL({'crs':g['crs'],'crs_transform':list(tr)[:6],'dimensions':[w,h],'format':'GEO_TIFF','filePerBand':False})
            with requests.get(url,timeout=240) as res:
                if not res.ok: raise RuntimeError(f'HTTP {res.status_code}: {res.text[:1000]}')
                payload=res.content
        except Exception as exc:
            msg=str(exc).lower()
            if max(h,w)>32 and any(x in msg for x in ('too large','memory limit','memory capacity','timed out','http 503','http 504')):
                print('Subdividing',path.name,h,w,flush=True)
                if w>=h: m=w//2;fetch(r,c,h,m);fetch(r,c+m,h,w-m)
                else: m=h//2;fetch(r,c,m,w);fetch(r+m,c,h-m,w)
                return
            raise
        with MemoryFile(payload) as mem,mem.open() as src:
            assert src.shape==(h,w) and src.count==len(names) and src.crs==rio.crs.CRS.from_user_input(g['crs'])
            assert src.transform.almost_equals(tr,precision=1e-6); tile=src.read().astype(np.float32); tile[tile==ph.NODATA]=np.nan;out[:,r:r+h,c:c+w]=tile
    fetch(0,0,*ph.shape(g));ph.write_tif(path,out,g,names);print(path.name,ph.shape(g),flush=True)
