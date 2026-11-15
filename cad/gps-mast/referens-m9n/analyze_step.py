import FreeCAD as App, Part, Import, json
doc=App.newDocument('m')
Import.insert('/workspace/gps-mount/m9n/M9N-5883.step','m')
out=[]
for o in doc.Objects:
    if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Solids:
        b=o.Shape.BoundBox
        out.append((o.Label,[round(v,3) for v in (b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)]))
for l,b in out: print(l,b)
# PCB holes
for o in doc.Objects:
    if hasattr(o,'Shape') and o.Label.lower().startswith(('pcb','board')) and o.Shape.Solids:
        print('==',o.Label, o.Shape.Volume)
        for f in o.Shape.Faces:
            s=f.Surface
            if 'Cylinder' in str(type(s)):
                print(' cyl r=%.3f c=(%.3f,%.3f,%.3f) axis=%s'%(s.Radius,s.Center.x,s.Center.y,s.Center.z,s.Axis))
        for w in o.Shape.Faces[0].Wires: pass
        # top face edges
        tops=[f for f in o.Shape.Faces if abs(f.normalAt(0,0).z)>0.99]
        for f in tops[:2]:
            print(' planar z',round(f.CenterOfMass.z,3),'area',round(f.Area,2),'wires',len(f.Wires),'outer bb',f.OuterWire.BoundBox)
            for w in f.Wires[1:]:
                bb=w.BoundBox; print('   hole wire c=(%.3f,%.3f) d=%.3f x %.3f'%(bb.Center.x,bb.Center.y,bb.XLength,bb.YLength))
