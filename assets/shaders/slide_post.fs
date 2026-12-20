#version 330

in vec2 fragTexCoord;
in vec4 fragColor;

uniform sampler2D texture0;
uniform float slideIntensity; // 0.0 = normal, 1.0 = pico do slide
uniform float time;

out vec4 finalColor;

void main()
{
    vec2 uv = fragTexCoord;
    vec2 center = vec2(0.5, 0.5);
    vec2 dir = uv - center;
    float dist = length(dir);

    if (slideIntensity <= 0.001)
    {
        finalColor = texture(texture0, uv);
        return;
    }

    // Aberração cromática nas bordas durante o impulso
    float chroma = slideIntensity * dist * 0.018;
    float r = texture(texture0, uv + dir * chroma).r;
    float g = texture(texture0, uv).g;
    float b = texture(texture0, uv - dir * chroma).b;
    vec3 col = vec3(r, g, b);

    // Linhas de velocidade radiais nas bordas (estilo CoD / ação)
    float angle = atan(dir.y, dir.x);
    float rays = sin(angle * 28.0 + time * 14.0) * 0.5 + 0.5;
    float rayMask = smoothstep(0.32, 0.72, dist) * pow(rays, 6.0);
    col += vec3(0.75, 0.90, 1.0) * rayMask * slideIntensity * 0.35;

    // Vinheta dinâmica nas bordas para dar sensação de túnel/impulso
    float vignette = smoothstep(0.28, 0.95, dist) * slideIntensity * 0.55;
    col *= (1.0 - vignette);

    finalColor = vec4(col, 1.0);
}