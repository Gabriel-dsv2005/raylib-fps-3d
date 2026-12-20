# Build para Android (net10.0-android)

Este projeto já inclui:
- Controles **Touch** automáticos em [TouchControls.cs](../src/TouchControls.cs) (joystick virtual à esquerda, câmera por toque à direita, botões `TIRO`, `MIRA`, `PULO`, `SLIDE`, `ARMA`, `CAM`).
- Shaders convertidos para **OpenGL ES 3.0** (`#version 300 es`) em [assets/shaders/gles/](../assets/shaders/gles/).
- Projeto Android base em [Game.Android.csproj](Game.Android.csproj).

## Pré-requisitos na sua máquina
1. Instalar o workload Android do .NET 10:
   ```powershell
   dotnet workload install android
   ```
2. Ter o Android SDK + NDK instalados (via Visual Studio ou Android Studio).
3. Colocar a biblioteca nativa `libraylib.so` compilada para `arm64-v8a` em:
   `android/libs/arm64-v8a/libraylib.so`
   (e referenciar `<AndroidNativeLibrary Include="libs\arm64-v8a\libraylib.so" />` no `Game.Android.csproj`).

## Como gerar o APK
```powershell
cd android
dotnet publish -c Release -f net10.0-android
```
