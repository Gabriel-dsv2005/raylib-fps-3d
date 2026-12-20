#version 330

in vec3 fragPos;
in vec2 fragUV;

uniform float uTime;
uniform vec3 uViewPos;
uniform vec3 uSunDir;

out vec4 finalColor;

void main()
{
    vec2 p = fragPos.xz;
    // Derivadas rapidas de multiplas ondas (sem precisar de texture lookup)
    float dx = cos(p.x * 0.55 + uTime * 1.7) * 0.08
             + cos(p.x * 1.15 - p.y * 0.70 + uTime * 2.3) * 0.05
             - sin(p.x * 2.10 + p.y * 1.40 - uTime * 2.9) * 0.03;
    float dz = sin(p.y * 0.50 - uTime * 1.4) * 0.08
             - cos(p.x * 0.70 + p.y * 1.10 + uTime * 2.1) * 0.05
             + cos(p.x * 1.60 - p.y * 2.00 + uTime * 3.1) * 0.03;

    vec3 N = normalize(vec3(-dx, 1.0, -dz));
    vec3 V = normalize(uViewPos - fragPos);
    vec3 L = normalize(uSunDir);
    vec3 H = normalize(L + V);

    float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.0);
    vec3 deepCol    = vec3(0.03, 0.17, 0.23);
    vec3 shallowCol = vec3(0.08, 0.34, 0.38);
    vec3 skyCol     = vec3(0.52, 0.74, 0.92);

    vec3 waterCol = mix(deepCol, shallowCol, 0.35 + 0.25 * sin(p.x * 0.08 + p.y * 0.08));
    waterCol = mix(waterCol, skyCol, clamp(fresnel * 0.78 + 0.08, 0.0, 0.88));

    // Brilho especular do sol nas ondulações
    float spec = pow(max(dot(N, H), 0.0), 96.0);
    waterCol += vec3(1.0, 0.96, 0.86) * spec * 1.35;

    // Leve espuma procedural nas cristas
    float crest = smoothstep(0.085, 0.145, abs(dx) + abs(dz));
    waterCol = mix(waterCol, vec3(0.82, 0.90, 0.93), crest * 0.28);

    float alpha = clamp(0.66 + fresnel * 0.28, 0.66, 0.94);
    finalColor = vec4(waterCol, alpha);
}