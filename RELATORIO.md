# Relatório Técnico e Diagnóstico — Projeto Game

## 1. O que aconteceu e por que o Player "bugou"

Ao inspecionar o código-fonte em `C:\Users\gabrd\Desktop\Game`, identificamos que o arquivo `src/Player.cs` **não foi perdido nem estava vazio**, mas havia sido sobrescrito em uma sessão anterior com problemas de lógica e integração com o `Program.cs`:

1. **Movimento lateral (A/D) invertido em `src/Player.cs`**:
   - O vetor lateral usava `Vector3.Cross(Vector3.UnitY, forward)`. No sistema de coordenadas destro da Raylib (`+Y` para cima), esse produto vetorial aponta para a **esquerda**, invertendo as teclas `A` e `D`.
2. **Personagem travado no ar (`IsGrounded = false`)**:
   - O `Program.cs` limpa `world.Colliders.Clear()` a cada frame para evitar colisões travadas com caixas grandes do `mapa.glb`, e tentava compensar ajustando `player.Position.Y` depois via `MapHelper.TryGetGroundY`.
   - Porém, `Player.Update` não recebia a altura do terreno (`MapHelper`) e não tinha fallback de chão, fazendo `_isGrounded` ficar **sempre `false`**.
   - Consequências diretas:
     - **Pulo (`Espaço`)** não funcionava;
     - **Slide (`Shift + C/Ctrl`)** não ativava;
     - Em **3ª pessoa**, o `CharacterSystem` ficava preso na animação `Jump` o tempo todo.
3. **Mira (ADS) e Slide sem controle completo de câmera**:
   - `Camera.Up` não recebia inclinação (*roll*) durante o slide.
   - `Camera.FovY` só era atualizado quando `aimLerp < 0.05f`, impedindo zoom suave no ADS da AK-47/Pistola e travando a transição ao sair da luneta da Sniper.
4. **Falta de API direcional no `Player` e chamadas duplicadas no `Program.cs`**:
   - `CharacterSystem` lia teclas diretamente em vez de ler o estado do `Player` (`IsMovingForward`, `IsMovingBackward`, `IsStrafingLeft`, `IsStrafingRight`).
   - `mapHelper.DrawWater(...)` estava sendo chamado duas vezes por frame no `Program.cs`.

---

## 2. Correções aplicadas

### `src/Player.cs`
- Corrigido o vetor lateral para `Vector3.Normalize(Vector3.Cross(forward, Vector3.UnitY))` (teclas `A` e `D` na direção correta).
- Mantido controle suave de mouse (`UpdateLook()` com `_yaw` e `_pitch`, sensibilidade `0.0022f`, sem sobrescrever `Camera.Up` nem `FovY` com `Raylib.UpdateCamera`).
- Adicionadas propriedades direcionais públicas: `IsMovingForward`, `IsMovingBackward`, `IsStrafingLeft`, `IsStrafingRight`, além de `SlideEffectIntensity` com decaimento suave.
- Integrado `MapHelper?` e `bool lockFovForScope` ao `Player.Update(...)`:
  - Detecção de chão usando `mapHelper.TryGetGroundY(...)` (corrigindo `_isGrounded`, pulo, slide e animações);
  - Inclinação lateral da câmera (`Camera.Up`) durante o slide;
  - Interpolação suave de `Camera.FovY` entre normal (`72`), corrida (`78`), slide (`84`) e mira ADS (`52`), respeitando a luneta da Sniper (`18` controlada pelo `WeaponSystem`).
- Adicionado método `SnapToPosition(Vector3 feetPosition)` para spawn limpo na vila (`R` ou início do jogo).

### `Program.cs`
- Removido o loop antigo que brigava com a gravidade do `Player`.
- Atualizada a chamada para `player.Update(dt, world.Colliders, weapon.AimLerp, audio, weapon.IsSniperScoped, mapHelper)`.
- Garantido `activeCam.Up = Vector3.UnitY` no modo 3ª pessoa.
- Removida a chamada duplicada de `mapHelper.DrawWater(player.Camera.Position)` e corrigida a codificação UTF-8 dos comentários.

### `src/CharacterSystem.cs`
- Atualizado para ler `player.IsMovingForward`, `player.IsMovingBackward`, `player.IsStrafingLeft` e `player.IsStrafingRight` diretamente do `Player`.

### `src/CharacterSystem.cs`, `src/WeaponSystem.cs`, `src/Player.cs` e `Program.cs` (3ª Pessoa, Mira, Corrida e Slide)
- **Arma na mão em 3ª pessoa**: `CharacterSystem.GetRightHandWorldMatrix(...)` lê a pose animada do osso `mixamorig1:RightHand` de `homen.glb` e `WeaponSystem.DrawThirdPerson(...)` renderiza a arma equipada (AK-47, Sniper, Pistola ou Faca) diretamente na mão do personagem (ocultando ao ativar modo desarmado com `B`).
- **Câmera 3ª pessoa sobre o ombro**: Usa inclinação vertical completa (*pitch*), deslocamento lateral no ombro direito, aproximação ao mirar (botão direito) e disparo alinhado ao centro da mira.
- **Mira reduzida**: `WeaponSystem.DrawCrosshair(...)` reduzida e mais nítida, exibida tanto em 1ª quanto em 3ª pessoa.
- **Corrida e Slide**: Sprint restrito a avanço frontal (`W`), slide com impulso mais forte (`1.48x` -> `0.72x` do sprint), *cooldown* após o término e animações de `Slide` (`3.2x`), `Jump` (`2.2x`) e `Run` (`1.15x`) sincronizadas com a física.

### `src/MapHelper.cs` e `src/Player.cs` (Colisão com casas e performance)
- Substituída a varredura de 32 raycasts horizontais por frame por colisão OBB (caixa orientada) exata usando `HOUSE_0..HOUSE_5` do `mapa_info.txt`, eliminando a queda de FPS.
- Corrigido `MapHelper.TryGetGroundY(...)` para limitar o degrau máximo a `0.55f` e exigir `hit.Normal.Y >= 0.45f`, evitando que o jogador seja teleportado para o telhado/beiral ao encostar nas casas.

### `src/RenderSystem.cs` e `Program.cs` (Sistema de Renderização)
- Criado `src/RenderSystem.cs` centralizando a renderização 3D/2D em passe único (removendo a renderização duplicada do `mapa.glb` que ocorria entre `World.Draw()` e `MapHelper.DrawTerrain()`).
- Adicionado frustum/distance culling por esfera envolvente nas malhas de `World.MapModel` e toggle `F3` para os eixos de debug.

### `assets/shaders/lighting.fs`
- Removido caractere inválido `` `n `` na linha 45 (`float fogFactor = ...;`n    fogFactor = 0.0;`), que quebrava a compilação GLSL do `LightShader` e deixava as armas (`ak47.glb`, `sniper.glb`, `pistol.glb`, `knife.glb`) e o personagem em 3ª pessoa (`homen.glb`) invisíveis.

---

## 3. Verificação de Compilação

- Comando executado: `dotnet build --no-restore`
- Resultado: **Compilação com êxito — 0 Aviso(s), 0 Erro(s)** (`Game -> bin\Debug\net10.0\Game.dll`).

---

## 4. Repositório Git Local

Foi criado um repositório Git local na pasta `C:\Users\gabrd\Desktop\Game` com:
- `.gitignore` configurado para ignorar `bin/`, `obj/`, `.vs/`, arquivos `.user`/`.suo` e backups `.blend1`.
- Commit inicial contendo todo o código-fonte, assets, scripts e documentação (`README.md` e `RELATORIO.md`).

### Como publicar no GitHub (opcional, quando quiser enviar para a nuvem)
1. Crie um repositório vazio no GitHub (ex.: `https://github.com/SEU_USUARIO/Game.git`).
2. No PowerShell, dentro de `C:\Users\gabrd\Desktop\Game`, execute:
   ```powershell
   git remote add origin https://github.com/SEU_USUARIO/Game.git
   git branch -M main
   git push -u origin main
   ```
