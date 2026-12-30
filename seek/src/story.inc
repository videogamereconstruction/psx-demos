/* Story inserts. Each full page is split at a PS1 texture boundary.
   The moonlit wall occupies two vertically adjacent pages. */
static void page_load(int x,int y,int w,int h,uint8_t *data) {
    RECT r={x,y,w,h};
    DrawSync(0); LoadImage(&r,(uint32_t*)data); DrawSync(0);
}
static void backdrop(int y,int color) {
    quad(0,y,192,240,0,0,getTPage(2,0,320,0),0,color,0);
    quad(192,y,128,240,0,0,getTPage(2,0,512,0),0,color,0);
}
static void paper_load(uint8_t *data) {
    page_load(320,0,256,144,data);
    page_load(320,256,256,144,data+256*144*2);
}
static void scrap(int lower,int x,int y,int w,int h,int tilt,int c) {
    POLY_FT4 *q=(POLY_FT4*)pp;
    setPolyFT4(q); setRGB0(q,c,c*15/16,c*7/8);
    setXY4(q,x+tilt,y-tilt,x+w+tilt,y+tilt,x-tilt,y+h-tilt,x+w-tilt,y+h+tilt);
    setUV4(q,0,0,255,0,0,144,255,144); setTPage(q,2,0,320,lower*256); add(q);
}
static void threshold(int t) {
    backdrop(0,0x808080);
    int k=clamp((t-S(3.5))*4,0,256);
    k=k*(512-k)>>8;
    for(int j=0;j<2;j++){
        int x=119+51*j+lerp(0,163,t-S(5.3)-j*22,57);
        int d=clamp((S(6.2)+j*22-t)*3,0,130);
        for(int i=0;i<18;i++){
            int a=d*(18-i)/18;
            tile(x+(j?1:-1)*i,75+7*i,22+i,7,a,a,a,2);
        }
    }
    if(k){
        int h=1+k/7, w=70+k/6, y=78+(k*k>>10);
        POLY_FT4 *q=(POLY_FT4*)pp;
        setPolyFT4(q); setRGB0(q,68,83,99);
        setXY4(q,160-w/2+8,y,160+w/2-8,y-3,160-w/2,y+h,160+w/2,y+h-5);
        setUV4(q,255,112,0,112,255,0,0,0); setTPage(q,2,0,320,256); add(q);
    }
    fade(255-t*3); fade((t-S(8))*9);
}
static void letter(int t,int whole){
    tile(0,0,320,240,0,0,0,-1);
    int tilt=(isin(t*5)>>10)-3, y=whole?42:49;
    int width=256-((icos(t*5)+4096)>>8),x=160-width/2;
    scrap(0,x,y,width,144,tilt,121+flicker()/6);
    if(whole){
        int u=clamp(t-30,0,132), d=(132-u)*(132-u)/128;
        scrap(1,x+d/3,y+d+1,width,144,tilt+d/6,127);
    }
    fade(255-t*6); fade((t-(whole?S(7.5):S(12)))*9);
}
static void wall_load(void){
    load_all();
    page_load(320,0,320,240,at[STORY]);
    page_load(320,256,320,240,at[STORY]+153600);
}
static void wall_pan(int t,int cold){
    int u=clamp((t-90)*256/540,0,256);
    int y=cold?240*((u*u*(768-2*u))>>16)/256:lerp(110,136,t,800);
    int c=cold?0xb48d76:0x2329ba+(isin(t*19)>>8);
    backdrop(-y,c);
    quad(0,240-y,192,240,0,0,getTPage(2,0,320,256),0,c,0);
    quad(192,240-y,128,240,0,0,getTPage(2,0,512,256),0,c,0);
    if(!cold){
        POLY_FT4 *q=(POLY_FT4*)pp;
        setPolyFT4(q); setRGB0(q,135,54,35);
        setXY4(q,88,363-y,228,356-y,90,388-y,230,381-y);
        setUV4(q,0,94,255,94,0,144,255,144); setTPage(q,2,0,640,256); add(q);
    }
    if(cold && y<120){
        prop.m=models[3+M_MUSICBOX]; act(&prop,MUSICBOX_A_PLAY,0);
        prop.t=t; prop.at=(V3){0,-M(.058),M(.80)}; prop.yaw=1830+t/3; pose(&prop);
        Light l=sun_only; l.ar=64;l.ag=72;l.ab=96;
        MATRIX old=view;
        int c=icos(220),a=isin(220);
        view.m[1][1]=view.m[2][2]=c; view.m[1][2]=-a; view.m[2][1]=a;
        view.t[1]=a*prop.at.z>>12;
        gte_SetGeomOffset(160,120-y); draw_prop(&prop,&l,768);
        gte_SetGeomOffset(160,120); view=old;
    }
    fade(235-t*4); fade((t-(cold?S(14.5):S(13.5)))*9);
}
