import FreeCAD as App, Mesh, glob, os
doc=App.newDocument("SO1V6_with_DroneLeg_v3")
for f in sorted(glob.glob('/workspace/so1v6-assembly/parts_out/*.stl')):
    n=os.path.basename(f)[:-4]
    o=doc.addObject("Mesh::Feature",n.replace('@','_at').replace('(','_').replace(')','').replace('+','p').replace('-','_'))
    o.Mesh=Mesh.Mesh(f); o.Label=n
doc.recompute(); doc.saveAs('/workspace/so1v6-assembly/SO1V6_with_DroneLeg_v3.FCStd'); print('saved',len(doc.Objects))
