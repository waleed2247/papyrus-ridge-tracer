// SPDX-License-Identifier: MIT
// Branch-and-bound over rectangular blocks of native mesh cells. No decimation.
#include <algorithm>
#include <cmath>
#include <limits>
#include <vector>
#include <cstdint>

namespace {
struct V {
    double x,y,z;
    V operator-(V q) const {return {x-q.x,y-q.y,z-q.z};}
    V operator*(double t) const {return {x*t,y*t,z*t};}
    double dot(V q) const {return x*q.x+y*q.y+z*q.z;}
    V cross(V q) const {return {y*q.z-z*q.y,z*q.x-x*q.z,x*q.y-y*q.x};}
    double sq() const {return dot(*this);}
};
struct Box {
    V lo{1e30,1e30,1e30},hi{-1e30,-1e30,-1e30};
    void extend(V p){
        lo={std::min(p.x,lo.x),std::min(p.y,lo.y),std::min(p.z,lo.z)};
        hi={std::max(p.x,hi.x),std::max(p.y,hi.y),std::max(p.z,hi.z)};
    }
    bool empty()const {return lo.x>hi.x;}
    double bound(V p)const {
        auto d=[](double v,double a,double b){return std::max(0.,std::max(a-v,v-b));};
        return V{d(p.x,lo.x,hi.x),d(p.y,lo.y,hi.y),d(p.z,lo.z,hi.z)}.sq();
    }
};
double segment(V x,V u) {
    return (x-u*std::clamp(x.dot(u)/u.sq(),0.,1.)).sq();
}
double triangle(V p,V a,V b,V c) {
    V x=p-a, u=b-a, v=c-a, n=u.cross(v);
    double nn=n.sq();
    if(nn==0.) return std::numeric_limits<double>::infinity();
    double h=x.cross(v).dot(n), k=u.cross(x).dot(n);
    if(h>=0 && k>=0 && h+k<=nn) {
        double s=x.dot(n);return s*s/nn;
    }
    return std::min({segment(x,u),segment(x,v),segment(p-b,c-b)});
}
struct Node {
    Box box;
    int l=-1,r=-1;
    int top,bottom,left,right;
};
struct Index {
    const float *xyz;
    const uint8_t *valid;
    int width;
    std::vector<Node> nodes;
    V vertex(int i)const {
        auto x=xyz+3*i;return {x[0],x[1],x[2]};
    }
    int build(int a,int b,int c,int d) {
        // [a,b) × [c,d) enumerates top-left corners of native cells.
        Node cur;
        if((b-a)*(d-c)<=4){
            for(int i=a;i<=b;++i)for(int j=c;j<=d;++j) {
                int id=i*width+j;
                if(valid[id])cur.box.extend(vertex(id));
            }
            if(cur.box.empty())return -1;
        }else{
            if(b-a>=d-c){
                int m=(a+b)/2;
                cur.l=build(a,m,c,d);cur.r=build(m,b,c,d);
            }else{
                int m=(c+d)/2;
                cur.l=build(a,b,c,m);cur.r=build(a,b,m,d);
            }
            if(cur.l<0)return cur.r;
            if(cur.r<0)return cur.l;
            cur.box=nodes[cur.l].box;
            cur.box.extend(nodes[cur.r].box.lo);
            cur.box.extend(nodes[cur.r].box.hi);
        }
        cur.top=a;cur.bottom=b;cur.left=c;cur.right=d;
        nodes.push_back(cur);
        return int(nodes.size())-1;
    }
    double query(int id,V p,double best)const{
        auto &e=nodes[id];
        if(e.l<0){
            for(int i=e.top;i<e.bottom;++i)for(int j=e.left;j<e.right;++j){
                int a=i*width+j,b=a+1,c=a+width,d=c+1;
                if(!valid[a]||!valid[d])continue;
                V start=vertex(a),end=vertex(d);
                if(valid[b])best=std::min(best,triangle(p,start,vertex(b),end));
                if(valid[c])best=std::min(best,triangle(p,start,end,vertex(c)));
            }
            return best;
        }
        int l=e.l,r=e.r;
        double x=nodes[l].box.bound(p),y=nodes[r].box.bound(p);
        if(y<x){std::swap(x,y);std::swap(l,r);}
        if(x<=best)best=query(l,p,best);
        if(y<=best)best=query(r,p,best);
        return best;
    }
};
}
// Numpy buffers are C-contiguous, XYZ float32, validity uint8, answer float64.
extern "C" int measure(const float *xyz, const uint8_t *valid,int h,int w,
                       const float *pts, int count,double radius,double *output) {
    if(h<2||w<2||count<0||radius<0)return 1;
    try {
        Index index{xyz,valid,w,{}};
        int root=index.build(0,h-1,0,w-1);
        const double limit=radius*radius;
        const double cap=std::nextafter(limit,std::numeric_limits<double>::infinity());
        for(int i=0;i<count;i++){
            auto p=pts+3*i;
            double b=root<0?cap:index.query(root,V{p[0],p[1],p[2]},cap);
            output[i]=b<=limit?std::sqrt(b):std::numeric_limits<double>::infinity();
        }
        return 0;
    }catch(...){return 2;}
}
