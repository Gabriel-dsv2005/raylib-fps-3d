#version 300 es
precision mediump float;

in vec3 vertexPosition;
in vec2 vertexTexCoord;
in vec3 vertexNormal;

uniform mat4 mvp;
uniform mat4 matModel;
uniform float uTime;

out vec3 fragPos;
out vec2 fragUV;

void main()
{
    vec3 pos = vertexPosition;
    float wave = sin(pos.x * 0.45 + uTime * 1.6) * 0.09
               + cos(pos.z * 0.38 - uTime * 1.3) * 0.08
               + sin((pos.x + pos.z) * 0.25 + uTime * 2.1) * 0.05;
    pos.y += wave;

    vec4 worldPos = matModel * vec4(pos, 1.0);
    fragPos = worldPos.xyz;
    fragUV = vertexTexCoord;

    gl_Position = mvp * vec4(pos, 1.0);
}
