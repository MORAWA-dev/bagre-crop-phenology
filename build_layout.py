"""Portable QGIS layout using the exported phenological rasters."""
import os,sys,shutil
from pathlib import Path
mac=Path('/Applications/QGIS.app/Contents/Resources/qgis')
if mac.is_dir(): os.environ.setdefault('PROJ_DATA',str(mac/'proj'))
from qgis.core import *
from qgis.PyQt.QtGui import QColor,QFont
from qgis.PyQt.QtCore import Qt
src,out=map(lambda x:Path(x).resolve(),sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True);rasters=out/'rasters';rasters.mkdir(exist_ok=True)
app=QgsApplication([],False)
if mac.is_dir():app.setPrefixPath(str(mac),True)
app.initQgis();project=QgsProject.instance();crs=QgsCoordinateReferenceSystem('EPSG:32630');project.setCrs(crs)
for p in src.glob('*.tif'):shutil.copy2(p,rasters/p.name)
counts=['#452568','#4789a6','#4bad83','#e6ca4b'];status=['#d95f02','#bdbdbd','#1b9e77','#756bb1'];season=['#f3e8c8','#9dc99b','#459f85','#1c6c82','#173c66']
def layer(file,title,band,colors,interval=None):
    l=QgsRasterLayer(str(rasters/file),title);assert l.isValid() and l.crs()==crs
    if interval is None:
        start=1 if 'status' in file else 0
        names=['Fewer cycles','Same','More cycles','Lost support'] if start else ['0','1','2','3']
        l.setRenderer(QgsPalettedRasterRenderer(l.dataProvider(),band,[QgsPalettedRasterRenderer.Class(i+start,QColor(c),names[i]) for i,c in enumerate(colors)]))
    else:
        lo,hi=interval;sh=QgsColorRampShader(lo,hi);sh.setColorRampType(QgsColorRampShader.Interpolated);sh.setColorRampItemList([QgsColorRampShader.ColorRampItem(lo+(hi-lo)*i/(len(colors)-1),QColor(c),'') for i,c in enumerate(colors)]);rs=QgsRasterShader(lo,hi);rs.setRasterShaderFunction(sh);l.setRenderer(QgsSingleBandPseudoColorRenderer(l.dataProvider(),band,rs))
    project.addMapLayer(l);project.layerTreeRoot().findLayer(l.id()).setItemVisibilityChecked(False);return l
a=layer('phenology_2024.tif','2024 | detected cycles',1,counts);b=layer('phenology_2025.tif','2025 | detected cycles',1,counts)
c=layer('07_masked_2025_metrics.tif','2025 with 2024 gaps | detected cycles',1,counts);d=layer('07_gap_impact_status.tif','Controlled gap impact',1,status)
for year in [2024,2025]:
    for band,name,lim in [(2,'SOS',(-100,400)),(3,'POS',(1,366)),(4,'EOS',(1,550)),(5,'LOS',(40,250)),(6,'Amplitude',(0,1)),(7,'Dry-window peaks',(0,3)),(8,'Valid bins',(0,37)),(9,'Maximum gap (bins)',(0,15))]:layer(f'phenology_{year}.tif',f'{year} | {name}',band,season,lim)
for file,title in [('cycle_count_change_2025_minus_2024.tif','Apparent interannual count change'),('07_cycle_change_due_to_gaps.tif','Controlled count change')]: layer(file,title,1,['#b2182b','#fddbc7','#f7f7f7','#d1e5f0','#2166ac'],(-3,3))
extent=b.extent();project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(extent,crs));project.layerTreeRoot().findLayer(b.id()).setItemVisibilityChecked(True)
layout=QgsPrintLayout(project);layout.initializeDefaults();layout.setName('Phenology and observation bias');layout.pageCollection().pages()[0].setPageSize('A3',QgsLayoutItemPage.Landscape)
def place(it,x,y,w,h):layout.addLayoutItem(it);it.attemptMove(QgsLayoutPoint(x,y));it.attemptResize(QgsLayoutSize(w,h));return it
def label(s,x,y,w,h,size=10,bold=False):
    it=QgsLayoutItemLabel(layout);it.setText(s);it.setMargin(0);f=QFont('Helvetica Neue');f.setPointSizeF(size);f.setBold(bold);it.setFont(f);it.setFontColor(QColor('#173c42'));it.setVAlign(Qt.AlignVCenter);return place(it,x,y,w,h)
def box(x,y,w,h,color):
    it=QgsLayoutItemShape(layout);it.setShapeType(QgsLayoutItemShape.Rectangle);it.setSymbol(QgsFillSymbol.createSimple({'color':color,'outline_style':'no'}));return place(it,x,y,w,h)
label('When clouds erase growing seasons | Bagré, Burkina Faso',10,5,400,12,23,True)
label('Sentinel-2 NDVI | 2024–2025 | 40 m UTM 30N | controlled observation-gap experiment',10,17,400,8,12)
for i,(l,title) in enumerate([(a,'A. Original 2024'),(b,'B. Original 2025'),(c,'C. 2025 with 2024 gaps'),(d,'D. Impact of additional gaps')]):
    x=10+(i%2)*126;y=39+(i//2)*118; label(title,x,y-8,124,6,12,True);it=QgsLayoutItemMap(layout);place(it,x,y,115,105);it.setCrs(crs);it.setLayers([l]);it.setKeepLayerSet(True);it.storeCurrentLayerStyles();it.setKeepLayerStyles(True);it.zoomToExtent(extent);it.setFrameEnabled(True);it.setFrameStrokeColor(QColor('#aabbbb'))
    if i==0:reference=it
label('Detected complete vegetation cycles',270,32,140,8,14,True)
for i,col in enumerate(counts):box(270+i*34,44,9,5,col);label(str(i),281+i*34,43,20,7,10)
label('Controlled impact (D)',270,57,140,8,14,True)
for i,(col,name) in enumerate(zip(status,['Fewer cycles','Unchanged','More cycles','Lost annual support'])):box(270,69+i*9,7,5,col);label(name,280,68+i*9,130,7,10)
label('White: not eligible or unsupported.',270,107,140,7,10)
box(270,119,140,.3,'#aabbbb');label('Controlled experiment | 2025',270,124,140,9,15,True)
label('50,120 originally supported pixels',270,137,140,7,11,True);label('21,955 lost support (43.8%)',270,147,140,7,11);label('28,165 retained paired support',270,157,140,7,11)
label('95.5% of paired pixels: fewer cycles',270,170,140,8,12,True);label('28,248 → 1,355 detected cycles (−95.2%)',270,181,140,7,11)
label('No retained NDVI value was changed.',270,194,140,7,10);label('Detection loss is not actual crop loss.',270,203,140,7,10);label('No independent field validation.',270,212,140,7,10)
label('↑ N (grid north)',270,235,130,7,11,True);s=QgsLayoutItemScaleBar(layout);s.setStyle('Single Box');s.setLinkedMap(reference);s.applyDefaultSize();s.setUnits(Qgis.DistanceUnit.Kilometers);s.setUnitsPerSegment(2);s.setNumberOfSegments(2);s.setNumberOfSegmentsLeft(0);s.setUnitLabel('km');s.setHeight(2);layout.addLayoutItem(s);s.attemptMove(QgsLayoutPoint(270,246))
label('Ibrahim Kabore | November 2026 | Sentinel-2 SR and WorldCover 2021; 10-day bins; weighted Whittaker λ=10.',10,278,400,7,10)
label('Counts are algorithm-detected spectral cycles. 2024 coverage is poorer; apparent changes are not evidence of agricultural intensification.',10,287,400,7,10)
project.layoutManager().addLayout(layout);layout.setReferenceMap(reference);project.setFilePathStorage(Qgis.FilePathType.Relative);project.setFileName(str(out/'Bagre_Phenology.qgz'));assert project.write()
export=QgsLayoutExporter(layout);img=QgsLayoutExporter.ImageExportSettings();img.dpi=300;pdf=QgsLayoutExporter.PdfExportSettings();pdf.dpi=300
assert export.exportToImage(str(out/'Bagre_Phenology.png'),img)==QgsLayoutExporter.Success
assert export.exportToPdf(str(out/'Bagre_Phenology.pdf'),pdf)==QgsLayoutExporter.Success
print('QGIS layout exported',len(project.mapLayers()),'layers')
