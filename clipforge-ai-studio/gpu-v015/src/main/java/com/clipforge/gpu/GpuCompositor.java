package com.clipforge.gpu;

import android.opengl.GLES30;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;

/** GLES 3 compositor. All calls on the owning GL thread with a current context.
 * Input textures: 2D RGBA, normalized UV, same orientation; mask R in [0,1].
 * Output: current framebuffer. Inputs must not alias its color attachment.
 */
public final class GpuCompositor {
    private int program, vao, vbo;
    private int a, b, mask, mode, progress, texel, strength, threshold;
    private static final String VERT = "#version 300 es\n"+
        "layout(location=0) in vec2 pos; out vec2 uv;\n"+
        "void main(){uv=pos*0.5+0.5;gl_Position=vec4(pos,0.,1.);}";
    // Joint bilateral upsampling: mask samples weighted by local source color.
    // 3x3 neighborhood in mask texel space; no CPU readback.
    private static final String FRAG = "#version 300 es\n"+
        "precision highp float; in vec2 uv; out vec4 color;\n"+
        "uniform sampler2D A,B,M; uniform int mode; uniform float p,s,t; uniform vec2 mt;\n"+
        "float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}\n"+
        "float refine(vec2 u){float l=lum(texture(A,u).rgb);float sum=0.,w=0.;\n"+
        "for(int y=-1;y<=1;y++){for(int x=-1;x<=1;x++){vec2 d=vec2(float(x),float(y));vec2 v=clamp(u+d*mt,vec2(0.),vec2(1.));\n"+
        "float dl=lum(texture(A,v).rgb)-l;float k=exp(-dot(d,d)*.7-dl*dl*24.);sum+=k*texture(M,v).r;w+=k;}}return clamp(sum/max(w,.0001),0.,1.);}\n"+
        "void main(){vec4 c=texture(A,uv),d=texture(B,uv);\n"+
        "if(mode==1){color=mix(c,d,clamp(p,0.,1.));}"+
        "else if(mode==2){float edge=1.-smoothstep(p-.015,p+.015,uv.x);color=mix(c,d,edge);}"+
        "else if(mode==3){float m=refine(uv);color=mix(d,c,m);}"+
        "else if(mode==4){float m=refine(uv);float v=smoothstep(t-.05,t+.05,m);color=vec4(mix(c.rgb,d.rgb,v*clamp(s,0.,1.)),c.a);}"+
        "else{color=c;}}";
    private static int shader(int type,String source){
        int id=GLES30.glCreateShader(type);
        GLES30.glShaderSource(id,source);GLES30.glCompileShader(id);
        int[] ok=new int[1];GLES30.glGetShaderiv(id,GLES30.GL_COMPILE_STATUS,ok,0);
        if(ok[0]==0){String log=GLES30.glGetShaderInfoLog(id);GLES30.glDeleteShader(id);throw new IllegalStateException(log);}
        return id;
    }
    public void init(){
        if(program!=0) throw new IllegalStateException("already initialized");
        int vs=shader(GLES30.GL_VERTEX_SHADER,VERT),fs=0;
        try{
            fs=shader(GLES30.GL_FRAGMENT_SHADER,FRAG);
            program=GLES30.glCreateProgram();GLES30.glAttachShader(program,vs);GLES30.glAttachShader(program,fs);GLES30.glLinkProgram(program);
            int[] ok=new int[1];GLES30.glGetProgramiv(program,GLES30.GL_LINK_STATUS,ok,0);
            if(ok[0]==0)throw new IllegalStateException(GLES30.glGetProgramInfoLog(program));
            a=loc("A");b=loc("B");mask=loc("M");mode=loc("mode");progress=loc("p");texel=loc("mt");strength=loc("s");threshold=loc("t");
            int[] ids=new int[1];GLES30.glGenVertexArrays(1,ids,0);vao=ids[0];GLES30.glGenBuffers(1,ids,0);vbo=ids[0];
            FloatBuffer verts=ByteBuffer.allocateDirect(8*4).order(ByteOrder.nativeOrder()).asFloatBuffer();
            verts.put(new float[]{-1,-1,1,-1,-1,1,1,1}).position(0);
            GLES30.glBindVertexArray(vao);GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER,vbo);
            GLES30.glBufferData(GLES30.GL_ARRAY_BUFFER,32,verts,GLES30.GL_STATIC_DRAW);
            GLES30.glEnableVertexAttribArray(0);GLES30.glVertexAttribPointer(0,2,GLES30.GL_FLOAT,false,0,0);
            GLES30.glBindVertexArray(0);
        }catch(RuntimeException e){release();throw e;}finally{GLES30.glDeleteShader(vs);if(fs!=0)GLES30.glDeleteShader(fs);}
    }
    private int loc(String n){return GLES30.glGetUniformLocation(program,n);}
    /** mode 0 passthrough, 1 crossfade, 2 wipe, 3 foreground over B, 4 masked effect.
     * B must be a full-frame processed image for mode 4. Caller owns GL state.
     */
    public void draw(int textureA,int textureB,int maskTexture,int maskWidth,int maskHeight,
                     int width,int height,int effect,float p,float amount,float cut){
        if(program==0||width<=0||height<=0||maskWidth<=0||maskHeight<=0||effect<0||effect>4)
            throw new IllegalArgumentException("invalid compositor input");
        GLES30.glViewport(0,0,width,height);GLES30.glDisable(GLES30.GL_BLEND);GLES30.glDisable(GLES30.GL_DEPTH_TEST);GLES30.glDisable(GLES30.GL_SCISSOR_TEST);
        GLES30.glUseProgram(program);
        bind(0,textureA,a);bind(1,textureB,b);bind(2,maskTexture,mask);
        GLES30.glUniform1i(mode,effect);GLES30.glUniform1f(progress,clamp(p));
        GLES30.glUniform1f(strength,clamp(amount));GLES30.glUniform1f(threshold,clamp(cut));
        GLES30.glUniform2f(texel,1f/maskWidth,1f/maskHeight);
        GLES30.glBindVertexArray(vao);GLES30.glDrawArrays(GLES30.GL_TRIANGLE_STRIP,0,4);GLES30.glBindVertexArray(0);
    }
    private static float clamp(float x){return Math.max(0,Math.min(1,x));}
    private static void bind(int unit,int texture,int uniform){GLES30.glActiveTexture(GLES30.GL_TEXTURE0+unit);GLES30.glBindTexture(GLES30.GL_TEXTURE_2D,texture);GLES30.glUniform1i(uniform,unit);}
    public void release(){
        if(vbo!=0){GLES30.glDeleteBuffers(1,new int[]{vbo},0);vbo=0;}
        if(vao!=0){GLES30.glDeleteVertexArrays(1,new int[]{vao},0);vao=0;}
        if(program!=0){GLES30.glDeleteProgram(program);program=0;}
    }
}
