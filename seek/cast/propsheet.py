import preview as pv
pv.big('musicbox','play',(0,7,20),[pv.Cam((.16,.40,.28),(0,0,.075)),pv.Cam((-.22,.30,.20),(0.01,0,.085)),pv.Cam((.1,.17,.17),(0.045,0,.08))],lamp=(.25,.45,.45),out='big_musicbox.png',cols=3,zoom=2)
pv.big('door1','open',(0,8,30,47),[pv.Cam((0,3.3,1.35),(0,0,1.3))],lamp=(.7,1.5,1.5),out='big_door1.png',cols=2,zoom=2)
pv.big('door2','open',(0,10,20,35),[pv.Cam((0,2.6,1.1),(0,0,1.05))],lamp=(.5,1.4,1.3),out='big_door2.png',cols=2,zoom=2)
