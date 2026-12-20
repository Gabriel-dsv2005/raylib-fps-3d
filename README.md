# Meu Jogo 3D (Raylib-cs + .NET 10)

Jogo 3D em primeira e terceira pessoa desenvolvido em C# com **Raylib-cs 8.1.0** e **.NET 10**, com suporte a movimentação completa, sistema de armas, mira (ADS e luneta de Sniper), animações Mixamo em 3ª pessoa e terreno com água.

## Requisitos

- [.NET 10 SDK](https://dotnet.microsoft.com/)
- GPU com suporte a OpenGL 3.3+

## Como executar

```powershell
dotnet run
```

Para apenas compilar:

```powershell
dotnet build
```

## Controles

| Tecla / Mouse | Ação |
| :--- | :--- |
| `W` `A` `S` `D` | Caminhar / Strafe |
| `Mouse` | Olhar ao redor (esquerda/direita/cima/baixo) |
| `Shift` | Correr (Sprint) |
| `C` ou `Ctrl` | Agachar / Slide (enquanto corre) |
| `Espaço` | Pular |
| `Botão Esquerdo` | Atirar / Golpe corpo a corpo (Faca) |
| `Botão Direito` | Mirar (ADS / Luneta na Sniper) |
| `1` - `4` ou `Scroll` | Trocar arma (AK-47, Sniper, Pistola, Faca) |
| `V` | Alternar câmera 1ª / 3ª Pessoa |
| `B` | Alternar modo Armado / Base (em 3ª pessoa) |
| `R` | Reposicionar no ponto de spawn da vila |

## Estrutura do Projeto

- `Program.cs`: Loop principal, câmera 1ª/3ª pessoa, HUD e renderização.
- `src/Player.cs`: Física, câmera FPS, movimentação, sprint, agachamento, slide, pulo e colisão.
- `src/WeaponSystem.cs`: 4 armas (`ak47.glb`, `sniper.glb`, `pistol.glb`, `knife.glb`), viewmodel, ADS, luneta, recuo e projéteis.
- `src/CharacterSystem.cs`: Carregamento e máquina de estados de animações do personagem (`homen.glb` + `homen_anims.txt`).
- `src/MapHelper.cs`: Spawn da vila, raycast de altura do terreno (`mapa.glb`) e água (`mapa_agua.glb`).
- `src/World.cs`: Iluminação, shaders e raycast do cenário.
- `src/TargetSystem.cs`: Alvos e pontuação.
- `src/PostProcessSystem.cs`: Pós-processamento e efeito de velocidade no slide.
- `src/AudioSystem.cs` / `src/SkySystem.cs`: Áudio e céu procedural.
