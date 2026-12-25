#!/usr/bin/env python3
"""Transpile the GLSL ES 1.00 fragment shader in a sky.js file to C++ and build a CPU
reference renderer (ACES + sRGB, no bloom/post). Used only for local audit + previews."""
import re, sys, os, subprocess

BUILTINS = ['abs','acos','atan','clamp','cos','cross','dot','exp','floor','fract','length',
            'max','min','mix','mod','normalize','pow','sin','smoothstep','sqrt','step']

PRELUDE = r'''
#include <cmath>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <string>

struct vec2 {
  float x, y;
  vec2(): x(0), y(0) {}
  vec2(float a): x(a), y(a) {}
  vec2(float a, float b): x(a), y(b) {}
};
struct vec3 {
  float x, y, z;
  vec3(): x(0), y(0), z(0) {}
  vec3(float a): x(a), y(a), z(a) {}
  vec3(float a, float b, float c): x(a), y(b), z(c) {}
  vec3(const vec2& v, float c): x(v.x), y(v.y), z(c) {}
  vec2 xz() const { return vec2(x, z); }
  vec2 xy() const { return vec2(x, y); }
};
struct vec4 {
  float x, y, z, w;
  vec4(): x(0), y(0), z(0), w(0) {}
  vec4(float a): x(a), y(a), z(a), w(a) {}
  vec4(float a, float b, float c, float d): x(a), y(b), z(c), w(d) {}
  vec4(const vec3& v, float d): x(v.x), y(v.y), z(v.z), w(d) {}
};
#define V2(a,b) vec2(a,b)
#define V3(a,b,c) vec3(a,b,c)
inline vec2 operator+(const vec2&a,const vec2&b){return V2(a.x+b.x,a.y+b.y);}
inline vec2 operator-(const vec2&a,const vec2&b){return V2(a.x-b.x,a.y-b.y);}
inline vec2 operator*(const vec2&a,const vec2&b){return V2(a.x*b.x,a.y*b.y);}
inline vec2 operator/(const vec2&a,const vec2&b){return V2(a.x/b.x,a.y/b.y);}
inline vec2 operator*(const vec2&a,float b){return V2(a.x*b,a.y*b);}
inline vec2 operator*(float a,const vec2&b){return V2(a*b.x,a*b.y);}
inline vec2 operator/(const vec2&a,float b){return V2(a.x/b,a.y/b);}
inline vec2 operator+(const vec2&a,float b){return V2(a.x+b,a.y+b);}
inline vec2 operator-(const vec2&a,float b){return V2(a.x-b,a.y-b);}
inline vec2 operator-(const vec2&a){return V2(-a.x,-a.y);}
inline vec2& operator+=(vec2&a,const vec2&b){a.x+=b.x;a.y+=b.y;return a;}
inline vec2& operator-=(vec2&a,const vec2&b){a.x-=b.x;a.y-=b.y;return a;}
inline vec2& operator*=(vec2&a,float b){a.x*=b;a.y*=b;return a;}
inline vec2& operator*=(vec2&a,const vec2&b){a.x*=b.x;a.y*=b.y;return a;}
inline vec2& operator/=(vec2&a,float b){a.x/=b;a.y/=b;return a;}
inline vec3 operator+(const vec3&a,const vec3&b){return V3(a.x+b.x,a.y+b.y,a.z+b.z);}
inline vec3 operator-(const vec3&a,const vec3&b){return V3(a.x-b.x,a.y-b.y,a.z-b.z);}
inline vec3 operator*(const vec3&a,const vec3&b){return V3(a.x*b.x,a.y*b.y,a.z*b.z);}
inline vec3 operator/(const vec3&a,const vec3&b){return V3(a.x/b.x,a.y/b.y,a.z/b.z);}
inline vec3 operator*(const vec3&a,float b){return V3(a.x*b,a.y*b,a.z*b);}
inline vec3 operator*(float a,const vec3&b){return V3(a*b.x,a*b.y,a*b.z);}
inline vec3 operator/(const vec3&a,float b){return V3(a.x/b,a.y/b,a.z/b);}
inline vec3 operator+(const vec3&a,float b){return V3(a.x+b,a.y+b,a.z+b);}
inline vec3 operator-(const vec3&a,float b){return V3(a.x-b,a.y-b,a.z-b);}
inline vec3 operator-(const vec3&a){return V3(-a.x,-a.y,-a.z);}
inline vec3& operator+=(vec3&a,const vec3&b){a.x+=b.x;a.y+=b.y;a.z+=b.z;return a;}
inline vec3& operator-=(vec3&a,const vec3&b){a.x-=b.x;a.y-=b.y;a.z-=b.z;return a;}
inline vec3& operator*=(vec3&a,float b){a.x*=b;a.y*=b;a.z*=b;return a;}
inline vec3& operator*=(vec3&a,const vec3&b){a.x*=b.x;a.y*=b.y;a.z*=b.z;return a;}
inline vec3& operator/=(vec3&a,float b){a.x/=b;a.y/=b;a.z/=b;return a;}

inline float gl_abs(float x){return std::fabs(x);}
inline vec2 gl_abs(const vec2&v){return V2(std::fabs(v.x),std::fabs(v.y));}
inline float gl_floor(float x){return std::floor(x);}
inline vec2 gl_floor(const vec2&v){return V2(std::floor(v.x),std::floor(v.y));}
inline float gl_fract(float x){return x-std::floor(x);}
inline vec2 gl_fract(const vec2&v){return V2(v.x-std::floor(v.x),v.y-std::floor(v.y));}
inline float gl_sqrt(float x){return std::sqrt(x);}
inline float gl_exp(float x){return std::exp(x);}
inline float gl_pow(float a,float b){return std::pow(a,b);}
inline float gl_sin(float x){return std::sin(x);}
inline float gl_cos(float x){return std::cos(x);}
inline float gl_acos(float x){return std::acos(x);}
inline float gl_atan(float y,float x){return std::atan2(y,x);}
inline float gl_mod(float x,float y){return x-y*std::floor(x/y);}
inline float gl_mix(float a,float b,float t){return a+(b-a)*t;}
inline vec3 gl_mix(const vec3&a,const vec3&b,float t){return V3(a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t);}
inline float gl_clamp(float x,float a,float b){return std::fmin(std::fmax(x,a),b);}
inline float gl_max(float a,float b){return std::fmax(a,b);}
inline float gl_min(float a,float b){return std::fmin(a,b);}
inline float gl_step(float e,float x){return x>=e?1.0f:0.0f;}
inline float gl_smoothstep(float e0,float e1,float x){float t=gl_clamp((x-e0)/(e1-e0),0.0f,1.0f);return t*t*(3.0f-2.0f*t);}
inline float gl_length(const vec2&v){return std::sqrt(v.x*v.x+v.y*v.y);}
inline float gl_length(const vec3&v){return std::sqrt(v.x*v.x+v.y*v.y+v.z*v.z);}
inline float gl_dot(const vec2&a,const vec2&b){return a.x*b.x+a.y*b.y;}
inline float gl_dot(const vec3&a,const vec3&b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline vec2 gl_normalize(const vec2&v){float l=gl_length(v);return V2(v.x/l,v.y/l);}
inline vec3 gl_normalize(const vec3&v){float l=gl_length(v);return V3(v.x/l,v.y/l,v.z/l);}
inline vec3 gl_cross(const vec3&a,const vec3&b){return V3(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}

thread_local vec3 vDir;
vec3 uSunDir, uMoonDir;
float uMoonF=0.0f, uDay=0.0f, uDayRaw=0.0f, uStorm=0.0f, uTime=0.0f;
float uGlowW=1.0f, uShow=0.0f, uFlash=0.0f;
thread_local vec4 gl_FragColor;
'''

HARNESS = r'''
// ---- CPU harness: pinhole camera, ACES filmic + sRGB, PPM out -------------------------------
static inline float aces_curve(float v){ return (v*(v+0.0245786f)-0.000090537f)/(v*(0.983729f*v+0.4329510f)+0.238081f); }
static inline void tonemap(float& r,float& g,float& b,float exposure){
  r*=exposure/0.6f; g*=exposure/0.6f; b*=exposure/0.6f;
  float R=0.59719f*r+0.35458f*g+0.04823f*b;
  float G=0.07600f*r+0.90834f*g+0.01566f*b;
  float B=0.02840f*r+0.13383f*g+0.83777f*b;
  R=aces_curve(R); G=aces_curve(G); B=aces_curve(B);
  r=1.60475f*R-0.53108f*G-0.07367f*B;
  g=-0.10208f*R+1.10813f*G-0.00605f*B;
  b=-0.00327f*R-0.07276f*G+1.07602f*B;
  r=gl_clamp(r,0.0f,1.0f); g=gl_clamp(g,0.0f,1.0f); b=gl_clamp(b,0.0f,1.0f);
  auto srgb=[](float c){ return c<=0.0031308f?12.92f*c:1.055f*std::pow(c,1.0f/2.4f)-0.055f; };
  r=srgb(r); g=srgb(g); b=srgb(b);
}
int main(int argc,char**argv){
  // out.ppm W H yaw pitch fovY aspect sunx suny sunz moonx moony moonz moonF day dayRaw storm time exposure
  if(argc<20){ std::fprintf(stderr,"usage: %s out.ppm W H yaw pitch fovY aspect sunx suny sunz moonx moony moonz moonF day dayRaw storm time exposure [p|e] [glowW show flash]\n",argv[0]); return 2; }
  const char* outp=argv[1];
  int W=std::atoi(argv[2]), H=std::atoi(argv[3]);
  float yaw=std::atof(argv[4]), pitch=std::atof(argv[5]), fovY=std::atof(argv[6]), aspect=std::atof(argv[7]);
  uSunDir=vec3(std::atof(argv[8]),std::atof(argv[9]),std::atof(argv[10]));
  uMoonDir=vec3(std::atof(argv[11]),std::atof(argv[12]),std::atof(argv[13]));
  uMoonF=std::atof(argv[14]); uDay=std::atof(argv[15]); uDayRaw=std::atof(argv[16]);
  uStorm=std::atof(argv[17]); uTime=std::atof(argv[18]); float exposure=std::atof(argv[19]);
  bool equi = (argc>20 && argv[20][0]=='e');
  if(argc>21) uGlowW=std::atof(argv[21]);
  if(argc>22) uShow=std::atof(argv[22]);
  if(argc>23) uFlash=std::atof(argv[23]);
  float ty=std::tan(fovY*0.5f);
  vec3 fwd(std::sin(yaw)*std::cos(pitch),std::sin(pitch),std::cos(yaw)*std::cos(pitch));
  vec3 right=gl_normalize(gl_cross(vec3(0,1,0),fwd));
  vec3 up=gl_cross(fwd,right);
  std::vector<unsigned char> img((size_t)W*H*3);
  std::vector<float> raw((size_t)W*H*3);
  #pragma omp parallel for schedule(static)
  for(int py=0;py<H;++py){
    float sy=(1.0f-2.0f*(py+0.5f)/H)*ty;
    for(int px=0;px<W;++px){
      if(equi){
        float az=(2.0f*(px+0.5f)/W-1.0f)*3.14159265f;
        float el=(0.5f-(py+0.5f)/H)*3.14159265f;
        vDir=vec3(std::cos(el)*std::cos(az), std::sin(el), std::cos(el)*std::sin(az));
      } else {
        float sx=(2.0f*(px+0.5f)/W-1.0f)*ty*aspect;
        vDir=gl_normalize(fwd+right*sx+up*sy);
      }
      sky_main();
      float r=gl_FragColor.x,g=gl_FragColor.y,b=gl_FragColor.z;
      size_t ro=((size_t)py*W+px)*3;
      raw[ro]=r; raw[ro+1]=g; raw[ro+2]=b;
      tonemap(r,g,b,exposure);
      size_t o=((size_t)py*W+px)*3;
      img[o]=(unsigned char)std::fmin(255.0f,std::fmax(0.0f,r*255.0f+0.5f));
      img[o+1]=(unsigned char)std::fmin(255.0f,std::fmax(0.0f,g*255.0f+0.5f));
      img[o+2]=(unsigned char)std::fmin(255.0f,std::fmax(0.0f,b*255.0f+0.5f));
    }
  }
  FILE* f=std::fopen(outp,"wb");
  std::fprintf(f,"P6\n%d %d\n255\n",W,H);
  std::fwrite(img.data(),1,img.size(),f);
  std::fclose(f);
  std::string rp=std::string(outp)+".f32";
  FILE* rf=std::fopen(rp.c_str(),"wb");
  std::fwrite(raw.data(),sizeof(float),raw.size(),rf);
  std::fclose(rf);
  return 0;
}
'''

def extract(path):
    s = open(path).read()
    fs = re.search(r'const SKY_FS = `([\s\S]*?)`;', s).group(1)
    return fs

def transpile(fs):
    fs = re.sub(r'//[^\n]*', '', fs)
    fs = re.sub(r'#include\s*<[^>]+>', '', fs)
    fs = re.sub(r'^\s*(precision|uniform|varying)\b[^\n]*$', '', fs, flags=re.M)
    for b in BUILTINS:
        fs = re.sub(r'\b' + b + r'\s*\(', 'gl_' + b + '(', fs)
    fs = re.sub(r'\.(xz|xy|rgb|xyz|yz)\b(?!\s*\()', r'.\1()', fs)
    fs = re.sub(r'\bvoid\s+main\s*\(', 'void sky_main(', fs)
    return fs

def build(src_js, out_cpp, out_bin):
    fs = extract(src_js)
    code = PRELUDE + '\n' + transpile(fs) + '\n' + HARNESS
    os.makedirs(os.path.dirname(out_cpp) or '.', exist_ok=True)
    open(out_cpp, 'w').write(code)
    cmd = ['/opt/math/bin/g++', '-O3', '-fopenmp', '-std=c++17', '-o', out_bin, out_cpp]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-4000:]); raise SystemExit(1)
    print('built', out_bin)

if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2], sys.argv[3])
