#version 330

in vec3 fragPosition;
in vec2 fragTexCoord;
in vec4 fragColor;
in vec3 fragNormal;

uniform sampler2D texture0;
uniform vec4 colDiffuse;

uniform vec3 lightDir;
uniform vec4 lightColor;
uniform vec4 ambient;
uniform vec3 viewPos;
uniform vec3 fogColor;

out vec4 finalColor;

void main()
{
    vec4 texelColor = texture(texture0, fragTexCoord);
    vec3 normal = normalize(fragNormal);
    vec3 lDir = normalize(-lightDir);
    vec3 viewDir = normalize(viewPos - fragPosition);

    // Luz difusa (Sol)
    float diff = max(dot(normal, lDir), 0.0);
    vec3 diffuse = diff * lightColor.rgb;

    // Brilho especular (Blinn-Phong)
    vec3 halfDir = normalize(lDir + viewDir);
    float spec = pow(max(dot(normal, halfDir), 0.0), 32.0);
    vec3 specular = spec * lightColor.rgb * 0.35;

    // Rim lighting (luz de recorte nas bordas)
    float rim = 1.0 - max(dot(viewDir, normal), 0.0);
    rim = pow(rim, 3.0) * 0.30;
    vec3 rimLight = rim * vec3(0.85, 0.90, 1.0);

    vec4 baseColor = texelColor * colDiffuse * fragColor;
    vec3 lit = (ambient.rgb + diffuse + specular + rimLight) * baseColor.rgb;

    // Névoa atmosférica suave pela distância
    float dist = length(viewPos - fragPosition);
    float fogFactor = clamp((dist - 14.0) / 36.0, 0.0, 0.72);
    fogFactor = 0.0;
    vec3 finalRgb = mix(lit, fogColor, fogFactor);

    finalColor = vec4(finalRgb, baseColor.a);
}