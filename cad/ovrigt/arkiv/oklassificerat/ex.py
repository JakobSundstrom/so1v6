import Part, Mesh, MeshPart
s=Part.Shape(); s.read('/workspace/so1v6-assembly/userpi/x/Body.Shape.brp')
t=Part.Shape(); t.read('/workspace/so1v6-assembly/userpi/x/Pocket.Shape.brp')
print('valid',s.isValid(),'solids',len(s.Solids),'vol',s.Volume,'bb',s.BoundBox, 'tipvol',t.Volume)
m=MeshPart.meshFromShape(Shape=s,LinearDeflection=0.02,AngularDeflection=0.2)
m.write('/workspace/so1v6-assembly/userpi/user_pi_box_raw.stl')
for f in s.Faces:
    if f.Surface.__class__.__name__=='Cylinder':
        c=f.Surface; print('cyl r=%.3f c=(%.2f,%.2f,%.2f) ax=%s z=%.2f..%.2f'%(c.Radius,c.Center.x,c.Center.y,c.Center.z,tuple(round(a,2) for a in c.Axis),f.BoundBox.ZMin,f.BoundBox.ZMax))
