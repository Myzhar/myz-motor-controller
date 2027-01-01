// Routes a 4-layer board, or closes the connections another router left open: maze search, tracks in the way are ripped up and routed again.
// Three layers carry tracks: F.Cu, In2.Cu, B.Cu. In1.Cu is the ground plane: every ground pad has its own via to it, so GND is not routed here.
#include <bits/stdc++.h>
using namespace std; typedef float f;
const double G=0.1,CL=0.15,VR=0.25,EDGE=0.42,TT=-0.03; const int NL=3,ALL=(1<<NL)-1; int NX,NY,NC;
struct It{int k,net,fix,ls,pth;double w,x,y,u,v;vector<array<double,2>>p;bool dead=false;};   // k: 0 pad 1 track 2 via
vector<It> I; vector<string> nm; vector<double> wd; int NN;
double sd(double x,double y,double a,double b,double c,double d){double p=c-a,q=d-b,L=p*p+q*q,t=L>0?((x-a)*p+(y-b)*q)/L:0;t=max(0.,min(1.,t));return hypot(x-a-t*p,y-b-t*q);}
double dist(const It&i,double x,double y){ if(i.k==1)return sd(x,y,i.x,i.y,i.u,i.v)-i.w/2; if(i.k==2)return hypot(x-i.x,y-i.y)-VR;
 bool in=false;double m=1e9;int n=i.p.size();for(int a=0,b=n-1;a<n;b=a++){auto&P=i.p[a];auto&Q=i.p[b];m=min(m,sd(x,y,P[0],P[1],Q[0],Q[1]));if((P[1]>y)!=(Q[1]>y)&&x<(Q[0]-P[0])*(y-P[1])/(Q[1]-P[1])+P[0])in=!in;}return in?-m:m;}
void bb(const It&i,double r,int*o){double a,b,c,d;if(i.k==1){a=min(i.x,i.u)-i.w/2;c=max(i.x,i.u)+i.w/2;b=min(i.y,i.v)-i.w/2;d=max(i.y,i.v)+i.w/2;}else if(i.k==2){a=i.x-VR;c=i.x+VR;b=i.y-VR;d=i.y+VR;}else{a=b=1e9;c=d=-1e9;for(auto&q:i.p){a=min(a,q[0]);c=max(c,q[0]);b=min(b,q[1]);d=max(d,q[1]);}}
 o[0]=max(0,(int)floor((a-r)/G));o[1]=max(0,(int)floor((b-r)/G));o[2]=min(NX-1,(int)ceil((c+r)/G));o[3]=min(NY-1,(int)ceil((d+r)/G));}
template<class F>void ras(const It&i,double r,F fn){int o[4];bb(i,r,o);for(int y=o[1];y<=o[3];y++)for(int x=o[0];x<=o[2];x++)if(dist(i,x*G,y*G)<r)fn(y*NX+x);}
bool touch(const It&a,const It&b){ if(!(a.ls&b.ls))return false;
 auto ends=[&](const It&t,const It&o){if(t.k==1)return dist(o,t.x,t.y)<TT||dist(o,t.u,t.v)<TT; return dist(o,t.x,t.y)<TT;};return ends(a,b)||ends(b,a);}
vector<int> comp(int n,vector<int>&id){id.clear();for(int i=0;i<(int)I.size();i++)if(!I[i].dead&&I[i].net==n)id.push_back(i);int m=id.size();vector<int>c(m);iota(c.begin(),c.end(),0);function<int(int)>F=[&](int a){return c[a]==a?a:c[a]=F(c[a]);};
 for(int a=0;a<m;a++)for(int b=a+1;b<m;b++)if(F(a)!=F(b)&&touch(I[id[a]],I[id[b]]))c[F(a)]=F(b);for(int a=0;a<m;a++)c[a]=F(a);return c;}
int ncomp(int n){vector<int>id,c=comp(n,id);set<int>s;for(int a=0;a<(int)id.size();a++)if(I[id[a]].k==0)s.insert(c[a]);return s.size();}
void prune(int n){ // remove loose track ends
 for(bool ch=true;ch;){ch=false;vector<int>id;for(int i=0;i<(int)I.size();i++)if(!I[i].dead&&I[i].net==n)id.push_back(i);
  for(int a:id){auto&t=I[a];if(t.fix||t.k==0||t.dead)continue;if(t.k==1){bool e[2]={false,false};for(int b:id)if(b!=a&&!I[b].dead&&(I[b].ls&t.ls)){auto&o=I[b];double r=TT;if(dist(o,t.x,t.y)<r)e[0]=true;if(dist(o,t.u,t.v)<r)e[1]=true;if(o.k==2||o.k==1){if(o.k==2?dist(t,o.x,o.y)<r&&0:false){}}}
    if(!e[0]||!e[1]){t.dead=true;ch=true;}}
   else{int l=0;for(int b:id)if(b!=a&&!I[b].dead&&touch(t,I[b]))l|=I[b].k==0?(I[b].ls):I[b].ls;if(!(l&(l-1))){t.dead=true;ch=true;}}}}}
f VC=20; // cost of a via, in 0.1 mm steps
vector<f> hist; mt19937 g; int GN=-1;
// cost of a step by layer and direction (horizontal, vertical, diagonal): In2 runs top to bottom, B left to right
const f LC[NL][3]={{1.f,1.f,1.f},{1.35f,1.f,1.2f},{1.f,1.35f,1.2f}};
// What never moves (pads, fixed tracks and vias), drawn once: for each track width and layer, and for vias, the net that owns a cell (FREE, or MANY).
const short FREE=-3,MANY=-2; map<int,array<vector<short>,NL>> FC; vector<short> FV;
void own(vector<short>&m,int k,int n){short v=n<0?MANY:n;if(m[k]==FREE)m[k]=v;else if(m[k]!=v)m[k]=MANY;}
void fixed(const It&i){double cl=(i.k==0&&i.net<0)?0.25:CL;for(auto&c:FC)for(int l=0;l<NL;l++)if(i.ls>>l&1)ras(i,cl+c.first/2000.+0.012,[&](int k){own(c.second[l],k,i.net);});
  ras(i,cl+VR+0.005,[&](int k){own(FV,k,i.net);});if(i.k==2||i.pth)ras(i,VR+0.16+0.15,[&](int k){own(FV,k,i.net);});}
void fixed_maps(){FV.assign(NC,FREE);for(double w:wd)FC[(int)lround(w*1000)];for(auto&c:FC)for(auto&m:c.second)m.assign(NC,FREE);
 for(auto&i:I)if(i.fix||i.k==0)fixed(i);
 for(auto&c:FC)for(int y=0;y<NY;y++)for(int x=0;x<NX;x++)if(min(min(x,NX-1-x),min(y,NY-1-y))*G<EDGE+c.first/2000.)for(auto&m:c.second)m[y*NX+x]=MANY;
 for(int y=0;y<NY;y++)for(int x=0;x<NX;x++)if(min(min(x,NX-1-x),min(y,NY-1-y))*G<EDGE+VR)FV[y*NX+x]=MANY;}
struct Pr{int n;double x[4];}; vector<Pr> PR;   // pad pairs routed first
int pad(int n,double x,double y){int b=-1;double m=1e9;for(int i=0;i<(int)I.size();i++)if(I[i].k==0&&I[i].net==n){double d=hypot(I[i].x-x,I[i].y-y);if(d<m){m=d;b=i;}}return b;}
bool route(int n,double PEN,vector<int>&ripped,const Pr*pq=nullptr){
 vector<int>id,c=comp(n,id);map<int,vector<int>>gr;for(int a=0;a<(int)id.size();a++)gr[c[a]].push_back(id[a]);
 vector<int>pc;for(auto&q:gr){bool p=false;for(int i:q.second)p|=I[i].k==0;if(p)pc.push_back(q.first);}if(pc.size()<2)return true;
 int src=pc[g()%pc.size()],dst=-1;if(pq){int A=pad(n,pq->x[0],pq->x[1]),Z=pad(n,pq->x[2],pq->x[3]);for(int a=0;a<(int)id.size();a++){if(id[a]==A)src=c[a];if(id[a]==Z)dst=c[a];}if(src==dst)return true;}double hw=wd[n]/2;
 // cost maps
 static vector<f> C[NL],V;static vector<char>T[NL];for(int l=0;l<NL;l++){C[l].assign(NC,0);T[l].assign(NC,0);}V.assign(NC,0);const f BL=1e6;
 auto&fc=FC[(int)lround(wd[n]*1000)];for(int k=0;k<NC;k++){for(int l=0;l<NL;l++)if(fc[l][k]!=FREE&&fc[l][k]!=n)C[l][k]=BL;if(FV[k]!=FREE&&FV[k]!=n)V[k]=BL;}
 for(auto&i:I)if(!i.dead){ if(i.net==n){ if(i.k==0)ras(i,VR+(i.pth?0.3:0.03),[&](int k){V[k]=BL;}); if(i.k==2)ras(i,0.32,[&](int k){V[k]=BL;}); continue;}
  if(i.fix||i.k==0)continue;const double cl=CL;
  for(int l=0;l<NL;l++)if(i.ls>>l&1)ras(i,cl+hw+0.012,[&](int k){if(C[l][k]<BL)C[l][k]=max(C[l][k],(f)PEN);});
  ras(i,cl+VR+0.005,[&](int k){if(V[k]<BL)V[k]=max(V[k],(f)PEN);}); if(i.k==2||i.pth)ras(i,VR+0.16+0.15,[&](int k){if(V[k]<BL)V[k]=max(V[k],(f)PEN);}); }
 if(nm[n].find("OSC_")!=string::npos)fill(V.begin(),V.end(),BL);   // the crystal stays on F.Cu
 static vector<f>D;static vector<int>pr;D.assign(NL*NC,1e9f);pr.assign(NL*NC,-1);typedef pair<f,int>Q;priority_queue<Q,vector<Q>,greater<Q>>q;
 auto seed=[&](const It&i,bool s){double r=i.k==0?-0.06:i.k==1?-min(i.w/2-0.01,0.09):-0.1;for(int l=0;l<NL;l++)if(i.ls>>l&1){int cnt=0;ras(i,r,[&](int k){cnt++;if(s){if(D[l*NC+k]>0){D[l*NC+k]=0;q.push({0,l*NC+k});}}else T[l][k]=1;});
   if(!cnt){int k=(int)round(i.y/G)*NX+(int)round(i.x/G);if(s){D[l*NC+k]=0;q.push({0,l*NC+k});}else T[l][k]=1;}}};
 for(auto&z:gr)if(dst<0||z.first==src||z.first==dst)for(int i:z.second)seed(I[i],z.first==src);
 int e=-1;const int dx[]={1,1,0,-1,-1,-1,0,1},dy[]={0,1,1,1,0,-1,-1,-1};
 while(!q.empty()){auto[dd,s]=q.top();q.pop();if(dd>D[s])continue;int l=s/NC,k=s%NC,x=k%NX,y=k/NX;if(T[l][k]){e=s;break;}
  for(int d=0;d<8;d++){int X=x+dx[d],Y=y+dy[d];if(X<0||Y<0||X>=NX||Y>=NY)continue;int K=Y*NX+X;f c2=C[l][K];if(c2>=BL){ if(!T[l][K]) continue; else continue;}
   f st=(d&1)?1.414f:1.f;f bend=0;int p=pr[s];if(p>=0&&p/NC==l){int pk=p%NC;int a=x-pk%NX,b=y-pk/NX;if(a!=dx[d]||b!=dy[d])bend=0.35;}
   f nd=dd+st*LC[l][d&1?2:dy[d]?1:0]+bend+st*c2*0.25f+hist[l*NC+K]*st;if(nd<D[l*NC+K]){D[l*NC+K]=nd;pr[l*NC+K]=s;q.push({nd,l*NC+K});}}
  if(V[k]<BL)for(int m=0;m<NL;m++)if(m!=l&&C[m][k]<BL){int o=m*NC+k;f nd=dd+VC+V[k]+C[m][k]*0.25f+hist[o];if(nd<D[o]){D[o]=nd;pr[o]=s;q.push({nd,o});}}}
 if(e<0)return false;
 vector<int>path;for(int s=e;s>=0;s=pr[s])path.push_back(s);reverse(path.begin(),path.end());
 if(path.size()<2){ // two pieces already cross here, but no track ends on the other: cut the tracks at this point, so that they join
  double x=(e%NC%NX)*G,y=(e%NC/NX)*G;size_t N=I.size();for(size_t i=0;i<N;i++){It&t=I[i];if(t.dead||t.net!=n||t.k!=1||t.fix==1||!(t.ls>>(e/NC)&1)||dist(t,x,y)>-min(t.w/2-0.01,0.09)||hypot(t.x-x,t.y-y)<0.05||hypot(t.u-x,t.v-y)<0.05)continue;
   It o=t;o.x=x;o.y=y;t.u=x;t.v=y;I.push_back(o);}
  return true;}
 vector<It>nw;size_t a=0;while(a+1<path.size()){int s=path[a],t=path[a+1];if(s/NC!=t/NC){It v;v.k=2;v.net=n;v.fix=0;v.ls=ALL;v.pth=1;v.x=(s%NC%NX)*G;v.y=(s%NC/NX)*G;nw.push_back(v);a++;continue;}
  int ddx=t%NC%NX-s%NC%NX,ddy=t%NC/NX-s%NC/NX;size_t b=a+1;while(b+1<path.size()&&path[b+1]/NC==s/NC&&path[b+1]%NC%NX-path[b]%NC%NX==ddx&&path[b+1]%NC/NX-path[b]%NC/NX==ddy)b++;
  It v;v.k=1;v.net=n;v.fix=0;v.ls=1<<(s/NC);v.pth=0;v.w=wd[n];v.x=(s%NC%NX)*G;v.y=(s%NC/NX)*G;v.u=(path[b]%NC%NX)*G;v.v=(path[b]%NC/NX)*G;nw.push_back(v);a=b;}
 // rip what the new copper touches
 set<int>rn;for(auto&o:I)if(!o.dead&&!o.fix&&o.k!=0&&o.net!=n)for(auto&v:nw)if(v.ls&o.ls){double m=1e9;double L=v.k==1?hypot(v.u-v.x,v.v-v.y):0;int S=max(1,(int)ceil(L/0.05));for(int i=0;i<=S;i++){double t=(double)i/S;m=min(m,dist(o,v.k==1?v.x+t*(v.u-v.x):v.x,v.k==1?v.y+t*(v.v-v.y):v.y));}
   double need=CL+(v.k==1?v.w/2:VR);if(v.k==2&&o.k==2)need=max(need,VR+0.3);if(m<need-0.0005){o.dead=true;rn.insert(o.net);break;}}
 for(int s:path){int k=s%NC;if(C[s/NC][k]>0&&C[s/NC][k]<BL)hist[s]+=1.0f;}
 for(auto&v:nw)I.push_back(v);for(int r:rn){prune(r);ripped.push_back(r);}return true;}
int main(int ac,char**av){ifstream fi(av[1]);g.seed(atoi(av[3]));double lim=atof(av[4]);double bw,bh;fi>>bw>>bh;NX=lround(bw/G)+1;NY=lround(bh/G)+1;NC=NX*NY;fi>>NN;nm.resize(NN);wd.resize(NN);for(int i=0;i<NN;i++)fi>>nm[i]>>wd[i];int m;fi>>m;for(int j=0;j<m;j++){string s;It i;fi>>s>>i.net;if(s=="C"){Pr q;q.n=i.net;for(double&x:q.x)fi>>x;PR.push_back(q);continue;}i.w=0;i.pth=0;
  if(s=="P"){int c;i.k=0;i.fix=1;fi>>i.ls>>i.pth>>i.x>>i.y>>c;i.p.resize(c);for(auto&p:i.p)fi>>p[0]>>p[1];}else if(s=="T"){i.k=1;fi>>i.fix>>i.ls>>i.w>>i.x>>i.y>>i.u>>i.v;}else{i.k=2;i.ls=ALL;i.pth=1;fi>>i.fix>>i.x>>i.y;}I.push_back(i);}
 for(int i=0;i<NN;i++)if(nm[i]=="GND")GN=i;hist.assign(NL*NC,0);fixed_maps();auto t0=chrono::steady_clock::now();auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-t0).count();};
 vector<int>bad,CN(NN,-1);auto scan=[&]{bad.clear();int o=0;for(int n=0;n<NN;n++){if(nm[n]=="GND"||nm[n].rfind("unconnected",0)==0)continue;if(CN[n]<0)CN[n]=ncomp(n);int c=CN[n];if(c>1){bad.push_back(n);o+=c-1;}}return o;};
 int op=scan(),best=op;vector<It>B=I;printf("start open %d:",op);for(int n:bad)printf(" %s",nm[n].c_str());puts("");int it=0;
 // the short links first (crystal, capacitors, eFuse parts), straight to their pins; nothing moves them afterwards
 for(auto&q:PR){vector<int>r;if(!route(q.n,1e6,r,&q))printf("no path for a short link of %s\n",nm[q.n].c_str());for(auto&i:I)if(i.net==q.n&&!i.fix&&i.k!=0){i.fix=2;fixed(i);}CN[q.n]=-1;}
 set<int>shut;op=best=scan();B=I;
 while(!bad.empty()&&el()<lim){int n=bad[g()%bad.size()];vector<int>r;double P=4+min(40.0,it*0.15);bool ok=route(n,P,r);it++;if(!ok&&shut.insert(n).second)printf("no path %s\n",nm[n].c_str());
  I.erase(remove_if(I.begin(),I.end(),[](const It&i){return i.dead;}),I.end());CN[n]=-1;for(int q:r)CN[q]=-1;if(it%150==0)for(auto&h:hist)h*=0.5;op=scan();if(op<best){best=op;B=I;printf("%.0fs it %d open %d\n",el(),it,op);fflush(stdout);}}
 if(op>best)I=B;else best=op;scan();printf("end it %d best %d %.0fs:",it,best,el());for(int n:bad)printf(" %s",nm[n].c_str());puts("");
 // nothing open: route each net again through free space only, keep it when it gets shorter or loses vias
 auto cost=[&](int n){double c=0;for(auto&i:I)if(!i.dead&&!i.fix&&i.net==n)c+=i.k==2?VC*G:i.k==1?hypot(i.u-i.x,i.v-i.y):0;return c;};
 auto total=[&](const char*w){double L=0;int v=0;for(auto&i:I)if(!i.dead&&!i.fix){if(i.k==1)L+=hypot(i.u-i.x,i.v-i.y);v+=i.k==2;}printf("%s %.0fs: %.0f mm of track, %d vias\n",w,el(),L,v);};
 if(bad.empty()){total("before");fill(hist.begin(),hist.end(),0);vector<int>od;for(int n=0;n<NN;n++)if(cost(n)>0)od.push_back(n);double lim2=el()+atof(av[5]);
  for(bool ch=true;ch&&el()<lim2;){ch=false;shuffle(od.begin(),od.end(),g);for(int n:od){if(el()>lim2)break;double c0=cost(n);vector<It>K=I;I.erase(remove_if(I.begin(),I.end(),[&](const It&i){return i.dead||(i.net==n&&!i.fix&&i.k!=0);}),I.end());
   vector<int>r;bool ok=true;while(ok&&ncomp(n)>1)ok=route(n,1e6,r);if(ok)prune(n);if(!ok||!r.empty()||ncomp(n)>1||cost(n)>c0-0.05)I=K;else ch=true;}}
  total("after");}
 FILE*o=fopen(av[2],"w");for(auto&i:I)if(i.fix!=1&&!i.dead){if(i.k==1)fprintf(o,"T %s %d %g %.4f %.4f %.4f %.4f\n",nm[i.net].c_str(),i.ls,i.w,i.x,i.y,i.u,i.v);else if(i.k==2)fprintf(o,"V %s %.4f %.4f\n",nm[i.net].c_str(),i.x,i.y);}fclose(o);}
